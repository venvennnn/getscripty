from collections.abc import Generator
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from scripty_api.catalog import Catalog
from scripty_api.clock import utcnow
from scripty_api.db.models import User, UserSession
from scripty_api.db.session import get_session_factory
from scripty_api.security import decode_jwt
from scripty_api.settings import get_settings

_bearer = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


@dataclass(frozen=True)
class Principal:
    user: User
    session: UserSession


def get_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> Principal:
    token = credentials.credentials if credentials else request.cookies.get("scripty_session")
    if not token:
        raise HTTPException(status_code=401, detail="Sign in required.")
    settings = get_settings()
    try:
        payload = decode_jwt(token, settings)
        user_id = UUID(payload["sub"])
        session_id = UUID(payload["jti"])
    except (jwt.PyJWTError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Sign-in is not valid.") from exc
    user = db.get(User, user_id)
    record = db.get(UserSession, session_id)
    if (
        user is None
        or record is None
        or record.user_id != user.id
        or record.revoked_at is not None
        or record.expires_at <= utcnow()
    ):
        raise HTTPException(status_code=401, detail="Sign-in is not valid.")
    return Principal(user=user, session=record)


def get_catalog(request: Request) -> Catalog:
    catalog = getattr(request.app.state, "catalog", None)
    if not isinstance(catalog, Catalog):
        raise RuntimeError("Config catalog is not loaded.")
    return catalog


Db = Annotated[Session, Depends(get_db)]
Current = Annotated[Principal, Depends(get_principal)]
AppCatalog = Annotated[Catalog, Depends(get_catalog)]
