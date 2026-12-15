import logging
import secrets
from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select

from scripty_api.access import audit
from scripty_api.clock import utcnow
from scripty_api.db.models import MagicLink, Membership, User, UserSession, Workspace
from scripty_api.deps import Current, Db
from scripty_api.emailer import get_emailer
from scripty_api.security import hash_token, make_jwt
from scripty_api.settings import get_settings, include_dev_magic_link

router = APIRouter(tags=["auth"])
logger = logging.getLogger("scripty.auth")


class MagicLinkIn(BaseModel):
    email: EmailStr


class MagicLinkOut(BaseModel):
    message: str
    dev_magic_link: str | None = None


class VerifyIn(BaseModel):
    token: str = Field(min_length=20, max_length=500)


class UserOut(BaseModel):
    id: UUID
    email: str
    name: str | None


class WorkspaceOut(BaseModel):
    id: UUID
    name: str
    plan: str
    role: str
    training_opt_in: bool


class TokenOut(BaseModel):
    token: str
    token_type: str
    user: UserOut
    workspaces: list[WorkspaceOut]


class MeOut(BaseModel):
    user: UserOut
    workspaces: list[WorkspaceOut]


class MePatch(BaseModel):
    name: str | None = Field(default=None, max_length=120)


def _workspaces_for(db: Db, user: User) -> list[WorkspaceOut]:
    rows = db.execute(
        select(Workspace, Membership.role)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .where(Membership.user_id == user.id)
        .order_by(Workspace.created_at)
    ).all()
    return [
        WorkspaceOut(
            id=workspace.id,
            name=workspace.name,
            plan=workspace.plan,
            role=role,
            training_opt_in=workspace.training_opt_in,
        )
        for workspace, role in rows
    ]


def _set_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        domain=settings.cookie_domain,
        max_age=settings.jwt_ttl_seconds,
        path="/",
    )


@router.post("/auth/request", status_code=202, response_model_exclude_none=True)
def request_magic_link(body: MagicLinkIn, db: Db) -> MagicLinkOut:
    settings = get_settings()
    email = str(body.email).lower()
    recent = db.scalar(
        select(func.count())
        .select_from(MagicLink)
        .where(
            MagicLink.email == email,
            MagicLink.created_at >= utcnow() - timedelta(hours=1),
        )
    )
    if recent is not None and recent >= 5:
        raise HTTPException(
            status_code=429,
            detail="Too many sign-in links were requested for this email. Try again later.",
        )
    raw = secrets.token_urlsafe(32)
    link = MagicLink(
        email=email,
        token_hash=hash_token(raw),
        expires_at=utcnow() + timedelta(seconds=settings.magic_link_ttl_seconds),
    )
    db.add(link)
    db.commit()
    url = f"{settings.app_url.rstrip('/')}/auth/verify?token={raw}"
    domain = email.split("@")[-1]
    logger.info("magic link requested", extra={"email_domain": domain})
    try:
        get_emailer().send_magic_link(email, url)
    except Exception as exc:
        logger.error("magic link delivery failed", extra={"error_type": type(exc).__name__})
        raise HTTPException(
            status_code=502,
            detail="Could not send the sign-in email.",
        ) from exc
    dev_link = url if include_dev_magic_link(settings) else None
    return MagicLinkOut(
        message="If that address can receive mail, a sign-in link is on its way.",
        dev_magic_link=dev_link,
    )


@router.post("/auth/verify")
def verify_magic_link(body: VerifyIn, response: Response, db: Db) -> TokenOut:
    settings = get_settings()
    token_hash = hash_token(body.token.strip())
    record = db.scalar(select(MagicLink).where(MagicLink.token_hash == token_hash))
    if record is None:
        raise HTTPException(status_code=400, detail="This sign-in link is not valid.")
    if record.used_at is not None:
        raise HTTPException(status_code=400, detail="This sign-in link was already used.")
    if record.expires_at <= utcnow():
        raise HTTPException(status_code=400, detail="This sign-in link has expired.")
    record.used_at = utcnow()
    user = db.scalar(select(User).where(User.email == record.email))
    if user is None:
        user = User(email=record.email)
        db.add(user)
        db.flush()
    membership = db.scalar(select(Membership).where(Membership.user_id == user.id))
    if membership is None:
        workspace = Workspace(name="Personal", plan="free", training_opt_in=False)
        db.add(workspace)
        db.flush()
        db.add(Membership(user_id=user.id, workspace_id=workspace.id, role="owner"))
        db.flush()
        audit(
            db,
            workspace_id=workspace.id,
            actor_id=user.id,
            action="auth.sign_in",
            target=f"user:{user.id}",
            meta={"new_workspace": True},
        )
    else:
        audit(
            db,
            workspace_id=membership.workspace_id,
            actor_id=user.id,
            action="auth.sign_in",
            target=f"user:{user.id}",
            meta={"new_workspace": False},
        )
    session = UserSession(
        user_id=user.id,
        expires_at=utcnow() + timedelta(seconds=settings.jwt_ttl_seconds),
    )
    db.add(session)
    db.commit()
    db.refresh(user)
    db.refresh(session)
    token = make_jwt(user_id=user.id, session_id=session.id, settings=settings)
    _set_cookie(response, token)
    return TokenOut(
        token=token,
        token_type="bearer",
        user=UserOut(id=user.id, email=user.email, name=user.name),
        workspaces=_workspaces_for(db, user),
    )


@router.post("/auth/logout", status_code=204)
def logout(principal: Current, response: Response, db: Db) -> None:
    settings = get_settings()
    principal.session.revoked_at = utcnow()
    db.add(principal.session)
    db.commit()
    response.delete_cookie(settings.cookie_name, path="/", domain=settings.cookie_domain)


@router.get("/me")
def me(principal: Current, db: Db) -> MeOut:
    user = principal.user
    return MeOut(
        user=UserOut(id=user.id, email=user.email, name=user.name),
        workspaces=_workspaces_for(db, user),
    )


@router.patch("/me")
def update_me(body: MePatch, principal: Current, db: Db) -> MeOut:
    if body.name is None:
        raise HTTPException(status_code=400, detail="Nothing to update.")
    name = body.name.strip()
    principal.user.name = name or None
    db.add(principal.user)
    db.commit()
    db.refresh(principal.user)
    return me(principal, db)
