from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from scripty_api.access import READ_ROLES, WRITE_ROLES, audit, load_project, require_membership
from scripty_api.db.models import Asset, Membership, Project, Scan, Video, Workspace
from scripty_api.deps import Current, Db

router = APIRouter(tags=["projects"])


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    workspace_id: UUID | None = None


class ProjectPatch(BaseModel):
    name: str = Field(min_length=1, max_length=160)


class ProjectOut(BaseModel):
    id: UUID
    workspace_id: UUID
    name: str
    created_at: datetime
    video_count: int


class VideoOut(BaseModel):
    id: UUID
    project_id: UUID
    status: str
    filename: str | None
    duration_ms: int | None
    fps: float | None
    width: int | None
    height: int | None
    destinations: list[str]
    created_at: datetime
    latest_scan_id: UUID | None
    latest_scan_status: str | None


def _one_workspace(db: Db, user_id: UUID, workspace_id: UUID | None) -> UUID:
    rows = db.scalars(select(Membership.workspace_id).where(Membership.user_id == user_id)).all()
    if workspace_id is not None:
        return workspace_id
    if len(rows) == 1:
        return rows[0]
    if not rows:
        raise HTTPException(status_code=400, detail="You do not have a workspace yet.")
    raise HTTPException(status_code=400, detail="Choose a workspace.")


def _project_out(db: Db, project: Project) -> ProjectOut:
    count = db.scalar(select(func.count()).select_from(Video).where(Video.project_id == project.id))
    return ProjectOut(
        id=project.id,
        workspace_id=project.workspace_id,
        name=project.name,
        created_at=project.created_at,
        video_count=int(count or 0),
    )


def _filename(meta: object) -> str | None:
    if isinstance(meta, dict):
        name = meta.get("filename")
        if isinstance(name, str):
            return name
    return None


@router.post("/projects", status_code=201)
def create_project(body: ProjectIn, principal: Current, db: Db) -> ProjectOut:
    workspace_id = _one_workspace(db, principal.user.id, body.workspace_id)
    require_membership(db, principal.user, workspace_id, WRITE_ROLES)
    if db.get(Workspace, workspace_id) is None:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="The project name cannot be empty.")
    project = Project(workspace_id=workspace_id, name=name)
    db.add(project)
    db.flush()
    audit(
        db,
        workspace_id=workspace_id,
        actor_id=principal.user.id,
        action="project.create",
        target=f"project:{project.id}",
    )
    db.commit()
    db.refresh(project)
    return _project_out(db, project)


@router.get("/projects")
def list_projects(principal: Current, db: Db, workspace_id: UUID | None = None) -> list[ProjectOut]:
    chosen = _one_workspace(db, principal.user.id, workspace_id)
    require_membership(db, principal.user, chosen, READ_ROLES)
    projects = db.scalars(
        select(Project).where(Project.workspace_id == chosen).order_by(Project.created_at.desc())
    ).all()
    return [_project_out(db, project) for project in projects]


@router.get("/projects/{project_id}")
def get_project(project_id: UUID, principal: Current, db: Db) -> ProjectOut:
    project = load_project(db, principal.user, project_id, READ_ROLES)
    return _project_out(db, project)


@router.patch("/projects/{project_id}")
def update_project(
    project_id: UUID,
    body: ProjectPatch,
    principal: Current,
    db: Db,
) -> ProjectOut:
    project = load_project(db, principal.user, project_id, WRITE_ROLES)
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="The project name cannot be empty.")
    project.name = name
    db.commit()
    db.refresh(project)
    return _project_out(db, project)


@router.get("/projects/{project_id}/videos")
def list_videos(project_id: UUID, principal: Current, db: Db) -> list[VideoOut]:
    project = load_project(db, principal.user, project_id, READ_ROLES)
    videos = db.scalars(
        select(Video).where(Video.project_id == project.id).order_by(Video.created_at.desc())
    ).all()
    results: list[VideoOut] = []
    for video in videos:
        asset = db.get(Asset, video.asset_id)
        latest = db.scalar(
            select(Scan).where(Scan.video_id == video.id).order_by(Scan.created_at.desc()).limit(1)
        )
        results.append(
            VideoOut(
                id=video.id,
                project_id=video.project_id,
                status=video.status,
                filename=_filename(asset.meta if asset else None),
                duration_ms=video.duration_ms,
                fps=video.fps,
                width=video.width,
                height=video.height,
                destinations=list(video.destination_platforms),
                created_at=video.created_at,
                latest_scan_id=latest.id if latest else None,
                latest_scan_status=latest.status if latest else None,
            )
        )
    return results
