import secrets
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from scripty_api.access import WRITE_ROLES, audit, load_project, require_membership
from scripty_api.clock import utcnow
from scripty_api.db.models import Asset, Membership, UploadIntent, Video
from scripty_api.deps import AppCatalog, Current, Db
from scripty_api.security import hash_token
from scripty_api.settings import get_settings
from scripty_api.storage import FilesystemStorage, StorageError, get_storage
from scripty_api.uploads_policy import clean_filename, extension_for

router = APIRouter(tags=["media"])


class SignIn(BaseModel):
    filename: str = Field(min_length=1, max_length=200)
    content_type: str = Field(min_length=1, max_length=200)
    kind: str
    byte_size: int = Field(gt=0)
    workspace_id: UUID | None = None


class SignOut(BaseModel):
    storage_key: str
    upload_url: str
    headers: dict[str, str]
    expires_at: datetime


class AssetIn(BaseModel):
    storage_key: str = Field(min_length=1, max_length=500)
    kind: str
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    filename: str = Field(min_length=1, max_length=200)
    content_type: str = Field(min_length=1, max_length=200)
    byte_size: int = Field(gt=0)


class AssetOut(BaseModel):
    id: UUID
    kind: str
    filename: str
    sha256: str | None
    sha256_verified: bool
    byte_size: int


class VideoIn(BaseModel):
    project_id: UUID
    asset_id: UUID
    destinations: list[str] = []
    version_group_id: UUID | None = None


class VideoCreated(BaseModel):
    id: UUID
    project_id: UUID
    status: str
    filename: str | None
    duration_ms: int | None
    fps: float | None
    width: int | None
    height: int | None
    destinations: list[str]


def _workspace_id(db: Db, principal: Current, requested: UUID | None) -> UUID:
    if requested is not None:
        require_membership(db, principal.user, requested, WRITE_ROLES)
        return requested
    rows = db.scalars(
        select(Membership.workspace_id).where(Membership.user_id == principal.user.id)
    ).all()
    if len(rows) != 1:
        raise HTTPException(status_code=400, detail="Choose a workspace.")
    require_membership(db, principal.user, rows[0], WRITE_ROLES)
    return rows[0]


def _filename_from(meta: object) -> str | None:
    if isinstance(meta, dict):
        name = meta.get("filename")
        if isinstance(name, str):
            return name
    return None


@router.post("/uploads/sign")
def sign_upload(body: SignIn, principal: Current, db: Db) -> SignOut:
    settings = get_settings()
    if body.byte_size > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="That file is larger than the upload limit.")
    try:
        filename = clean_filename(body.filename)
        ext = extension_for(body.kind, filename, body.content_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    workspace_id = _workspace_id(db, principal, body.workspace_id)
    storage_key = f"{workspace_id}/{body.kind}/{uuid4()}{ext}"
    raw = secrets.token_urlsafe(32)
    expires_at = utcnow() + timedelta(seconds=settings.upload_url_ttl_seconds)
    db.add(
        UploadIntent(
            workspace_id=workspace_id,
            storage_key=storage_key,
            kind=body.kind,
            content_type=body.content_type,
            filename=filename,
            byte_size=body.byte_size,
            token_hash=hash_token(raw),
            expires_at=expires_at,
        )
    )
    db.commit()
    headers = {"Content-Type": body.content_type}
    if settings.storage_backend == "s3":
        try:
            upload_url = get_storage().presign_put(
                storage_key, body.content_type, settings.upload_url_ttl_seconds
            )
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail="Could not prepare storage for this upload.",
            ) from exc
    else:
        upload_url = f"{settings.api_url.rstrip('/')}/v1/uploads/direct/{raw}"
    return SignOut(
        storage_key=storage_key,
        upload_url=upload_url,
        headers=headers,
        expires_at=expires_at,
    )


@router.put("/uploads/direct/{token}", status_code=204)
async def direct_upload(token: str, request: Request, db: Db) -> Response:
    storage = get_storage()
    if not isinstance(storage, FilesystemStorage):
        raise HTTPException(
            status_code=404,
            detail="Direct upload is not available. Use the signed storage URL.",
        )
    intent = db.scalar(select(UploadIntent).where(UploadIntent.token_hash == hash_token(token)))
    if intent is None or intent.expires_at <= utcnow():
        raise HTTPException(status_code=404, detail="This upload link is not valid.")
    if intent.used_at is not None:
        raise HTTPException(status_code=409, detail="This upload was already registered.")
    path = storage.path_for(intent.storage_key)
    path.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    try:
        with path.open("wb") as handle:
            async for chunk in request.stream():
                total += len(chunk)
                if total > intent.byte_size:
                    raise HTTPException(
                        status_code=413,
                        detail="Upload is larger than the signed size.",
                    )
                handle.write(chunk)
    except HTTPException:
        path.unlink(missing_ok=True)
        raise
    except StorageError as exc:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if total == 0:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="The upload was empty.")
    return Response(status_code=204)


@router.post("/assets", status_code=201)
def register_asset(body: AssetIn, principal: Current, db: Db) -> AssetOut:
    intent = db.scalar(select(UploadIntent).where(UploadIntent.storage_key == body.storage_key))
    if intent is None or intent.expires_at <= utcnow():
        raise HTTPException(status_code=400, detail="This upload is not valid.")
    require_membership(db, principal.user, intent.workspace_id, WRITE_ROLES)
    if intent.used_at is not None:
        raise HTTPException(status_code=409, detail="This upload was already registered.")
    if (
        intent.kind != body.kind
        or intent.filename != clean_filename(body.filename)
        or intent.byte_size != body.byte_size
        or intent.content_type != body.content_type
    ):
        raise HTTPException(status_code=400, detail="The asset does not match the signed upload.")
    storage = get_storage()
    try:
        if not storage.exists(intent.storage_key):
            raise HTTPException(
                status_code=400,
                detail="The file was not found in storage. Upload it before registering the asset.",
            )
        actual_size = storage.size(intent.storage_key)
    except StorageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if actual_size != intent.byte_size:
        raise HTTPException(status_code=400, detail="The uploaded file size does not match.")
    verified = False
    if isinstance(storage, FilesystemStorage):
        digest = storage.sha256(intent.storage_key)
        if digest != body.sha256:
            raise HTTPException(
                status_code=400,
                detail="Checksum does not match the uploaded file.",
            )
        verified = True
    meta: dict[str, object] = {
        "filename": intent.filename,
        "content_type": intent.content_type,
        "byte_size": intent.byte_size,
    }
    if not verified:
        meta["sha256_note"] = (
            "Checksum stored as provided by the browser. The server has not hashed the object yet."
        )
    asset = Asset(
        workspace_id=intent.workspace_id,
        kind=intent.kind,
        storage_key=intent.storage_key,
        sha256=body.sha256,
        sha256_verified=verified,
        meta=meta,
    )
    intent.used_at = utcnow()
    db.add(asset)
    db.flush()
    audit(
        db,
        workspace_id=intent.workspace_id,
        actor_id=principal.user.id,
        action="asset.register",
        target=f"asset:{asset.id}",
        meta={"kind": asset.kind, "sha256_verified": verified},
    )
    db.commit()
    db.refresh(asset)
    return AssetOut(
        id=asset.id,
        kind=asset.kind,
        filename=intent.filename,
        sha256=asset.sha256,
        sha256_verified=asset.sha256_verified,
        byte_size=intent.byte_size,
    )


@router.post("/videos", status_code=201)
def create_video(
    body: VideoIn,
    principal: Current,
    db: Db,
    catalog: AppCatalog,
) -> VideoCreated:
    project = load_project(db, principal.user, body.project_id, WRITE_ROLES)
    asset = db.get(Asset, body.asset_id)
    if asset is None or asset.workspace_id != project.workspace_id or asset.kind != "video":
        raise HTTPException(status_code=400, detail="Choose a video asset from this workspace.")
    unknown = [item for item in body.destinations if catalog.platform(item) is None]
    if unknown:
        raise HTTPException(
            status_code=400,
            detail="Unknown destination: " + ", ".join(unknown),
        )
    video = Video(
        project_id=project.id,
        asset_id=asset.id,
        destination_platforms=list(dict.fromkeys(body.destinations)),
        version_group_id=body.version_group_id,
        status="uploaded",
        duration_ms=None,
        fps=None,
        width=None,
        height=None,
    )
    db.add(video)
    db.flush()
    audit(
        db,
        workspace_id=project.workspace_id,
        actor_id=principal.user.id,
        action="video.create",
        target=f"video:{video.id}",
    )
    db.commit()
    db.refresh(video)
    return VideoCreated(
        id=video.id,
        project_id=video.project_id,
        status=video.status,
        filename=_filename_from(asset.meta),
        duration_ms=video.duration_ms,
        fps=video.fps,
        width=video.width,
        height=video.height,
        destinations=list(video.destination_platforms),
    )
