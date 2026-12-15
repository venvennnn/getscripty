from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from scripty_api.access import READ_ROLES, WRITE_ROLES, audit, load_asset, load_project
from scripty_api.db.models import Project, Scan, Video
from scripty_api.deps import AppCatalog, Current, Db
from scripty_api.hashing import config_hash
from scripty_api.present import ScanOut, build_scan
from scripty_api.queueing import dispatch_scan

router = APIRouter(tags=["scans"])


class ScanIn(BaseModel):
    video_id: UUID
    layers: list[str] = Field(min_length=1)
    generator_target: str | None = None
    script_asset_id: UUID | None = None
    brief_asset_id: UUID | None = None
    reference_asset_ids: list[UUID] = []
    product_photo_asset_ids: list[UUID] = []


@router.post("/scans", status_code=201)
def create_scan(body: ScanIn, principal: Current, db: Db, catalog: AppCatalog) -> ScanOut:
    video = db.get(Video, body.video_id)
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found.")
    project = db.get(Project, video.project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Video not found.")
    load_project(db, principal.user, project.id, WRITE_ROLES)
    known_layers = {layer.id for layer in catalog.layers}
    unknown = [layer for layer in body.layers if layer not in known_layers]
    if unknown:
        joined = ", ".join(unknown)
        raise HTTPException(status_code=400, detail=f"Unknown inspection layer: {joined}")
    layers = list(dict.fromkeys(body.layers))
    if body.generator_target is not None and catalog.generator(body.generator_target) is None:
        raise HTTPException(status_code=400, detail="Unknown generator target.")
    inputs = _inputs(db, project.workspace_id, body)
    digest = config_hash(
        layers=layers,
        generator_target=body.generator_target,
        destinations=list(video.destination_platforms),
        thresholds_bytes=catalog.thresholds_bytes,
    )
    scan = Scan(
        video_id=video.id,
        layers_enabled=layers,
        generator_target=body.generator_target,
        inputs=inputs,
        config_hash=digest,
        status="queued",
        cost_estimate=None,
    )
    video.status = "scan_queued"
    db.add(scan)
    db.flush()
    audit(
        db,
        workspace_id=project.workspace_id,
        actor_id=principal.user.id,
        action="scan.create",
        target=f"scan:{scan.id}",
        meta={"layers": layers, "config_hash": digest},
    )
    db.commit()
    db.refresh(scan)
    error = dispatch_scan(scan.id)
    db.refresh(scan)
    if error:
        scan.error = error
        db.commit()
        db.refresh(scan)
    return build_scan(db, scan, catalog)


@router.get("/scans/{scan_id}")
def get_scan(scan_id: UUID, principal: Current, db: Db, catalog: AppCatalog) -> ScanOut:
    scan = db.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found.")
    video = db.get(Video, scan.video_id)
    if video is None:
        raise HTTPException(status_code=404, detail="Scan not found.")
    load_project(db, principal.user, video.project_id, READ_ROLES)
    return build_scan(db, scan, catalog)


def _inputs(db: Db, workspace_id: UUID, body: ScanIn) -> dict[str, object]:
    script_id = _optional_asset(db, workspace_id, body.script_asset_id, "script")
    brief_id = _optional_asset(db, workspace_id, body.brief_asset_id, "brief")
    references = [
        str(load_asset(db, workspace_id, asset_id, "image").id)
        for asset_id in body.reference_asset_ids
    ]
    photos = [
        str(load_asset(db, workspace_id, asset_id, "product_photo").id)
        for asset_id in body.product_photo_asset_ids
    ]
    return {
        "script_asset_id": script_id,
        "brief_asset_id": brief_id,
        "reference_asset_ids": references,
        "product_photo_asset_ids": photos,
        "note": "Stored with the scan. Not compared yet.",
    }


def _optional_asset(db: Db, workspace_id: UUID, asset_id: UUID | None, kind: str) -> str | None:
    if asset_id is None:
        return None
    asset = load_asset(db, workspace_id, asset_id, kind)
    return str(asset.id)
