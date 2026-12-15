import hashlib
from datetime import timedelta
from uuid import UUID

import jwt

from scripty_api.clock import utcnow
from scripty_api.settings import Settings


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def make_jwt(*, user_id: UUID, session_id: UUID, settings: Settings) -> str:
    now = utcnow()
    payload = {
        "sub": str(user_id),
        "jti": str(session_id),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=settings.jwt_ttl_seconds)).timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm="HS256")
    if isinstance(token, bytes):
        return token.decode("utf-8")
    return token


def decode_jwt(token: str, settings: Settings) -> dict[str, str]:
    data = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    subject = data.get("sub")
    session_id = data.get("jti")
    if not isinstance(subject, str) or not isinstance(session_id, str):
        raise jwt.InvalidTokenError("missing subject")
    return {"sub": subject, "jti": session_id}
