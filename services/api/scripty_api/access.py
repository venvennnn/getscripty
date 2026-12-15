from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from scripty_api.db.models import Asset, AuditEvent, Membership, Project, User

READ_ROLES = frozenset({"owner", "editor", "reviewer", "client-viewer"})
WRITE_ROLES = frozenset({"owner", "editor"})
OWNER_ROLES = frozenset({"owner"})


def membership_for(db: Session, user: User, workspace_id: UUID) -> Membership | None:
    return db.scalar(
        select(Membership).where(
            Membership.user_id == user.id,
            Membership.workspace_id == workspace_id,
        )
    )


def require_membership(
    db: Session,
    user: User,
    workspace_id: UUID,
    roles: frozenset[str],
) -> Membership:
    row = membership_for(db, user, workspace_id)
    if row is None or row.role not in roles:
        raise HTTPException(status_code=403, detail="You do not have access to this workspace.")
    return row


def load_project(
    db: Session,
    user: User,
    project_id: UUID,
    roles: frozenset[str],
) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    row = membership_for(db, user, project.workspace_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if row.role not in roles:
        raise HTTPException(
            status_code=403, detail="You do not have access to change this project."
        )
    return project


def load_asset(db: Session, workspace_id: UUID, asset_id: UUID, kind: str) -> Asset:
    asset = db.get(Asset, asset_id)
    if asset is None or asset.workspace_id != workspace_id:
        raise HTTPException(status_code=400, detail="That asset is not in this workspace.")
    if asset.kind != kind:
        label = kind.replace("_", " ")
        raise HTTPException(status_code=400, detail=f"That asset is not a {label}.")
    return asset


def audit(
    db: Session,
    *,
    workspace_id: UUID,
    actor_id: UUID | None,
    action: str,
    target: str,
    meta: dict[str, object] | None = None,
) -> None:
    db.add(
        AuditEvent(
            workspace_id=workspace_id,
            actor_id=actor_id,
            action=action,
            target=target,
            meta=meta or {},
        )
    )
