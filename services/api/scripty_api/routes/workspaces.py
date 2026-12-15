from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from scripty_api.access import OWNER_ROLES, READ_ROLES, audit, require_membership
from scripty_api.db.models import Membership, User, Workspace
from scripty_api.deps import Current, Db

router = APIRouter(tags=["workspaces"])


class WorkspacePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    training_opt_in: bool | None = None


class MemberOut(BaseModel):
    user_id: UUID
    email: str
    name: str | None
    role: str


class WorkspaceState(BaseModel):
    id: UUID
    name: str
    plan: str
    role: str
    training_opt_in: bool


@router.patch("/workspaces/{workspace_id}")
def update_workspace(
    workspace_id: UUID,
    body: WorkspacePatch,
    principal: Current,
    db: Db,
) -> WorkspaceState:
    if body.name is None and body.training_opt_in is None:
        raise HTTPException(status_code=400, detail="Nothing to update.")
    membership = require_membership(db, principal.user, workspace_id, OWNER_ROLES)
    workspace = db.get(Workspace, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    if body.name is not None:
        workspace.name = body.name.strip()
        if not workspace.name:
            raise HTTPException(status_code=400, detail="The workspace name cannot be empty.")
    if body.training_opt_in is not None:
        workspace.training_opt_in = body.training_opt_in
    audit(
        db,
        workspace_id=workspace.id,
        actor_id=principal.user.id,
        action="workspace.update",
        target=f"workspace:{workspace.id}",
        meta={"training_opt_in": workspace.training_opt_in},
    )
    db.commit()
    db.refresh(workspace)
    return WorkspaceState(
        id=workspace.id,
        name=workspace.name,
        plan=workspace.plan,
        role=membership.role,
        training_opt_in=workspace.training_opt_in,
    )


@router.get("/workspaces/{workspace_id}/members")
def list_members(workspace_id: UUID, principal: Current, db: Db) -> list[MemberOut]:
    require_membership(db, principal.user, workspace_id, READ_ROLES)
    rows = db.execute(
        select(User, Membership.role)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.workspace_id == workspace_id)
        .order_by(User.email)
    ).all()
    return [
        MemberOut(user_id=user.id, email=user.email, name=user.name, role=role)
        for user, role in rows
    ]
