"""Password hashing and signed access-token helpers."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from app.config import get_settings

ALGORITHM = "HS256"
password_hasher = PasswordHash.recommended()


class InvalidTokenError(Exception):
    """Raised when an access token cannot be trusted."""


def hash_password(password: str) -> str:
    """Return an Argon2id password hash; never persist plaintext passwords."""
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Safely compare a plaintext password against its stored hash."""
    return password_hasher.verify(password, password_hash)


def _secret() -> str:
    secret = get_settings().auth_secret
    if not secret:
        raise RuntimeError("AUTH_SECRET must be configured before issuing access tokens.")
    return secret


def create_access_token(user_id: UUID) -> str:
    """Create a short-lived signed bearer token for an active user."""
    settings = get_settings()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.auth_access_token_minutes)
    return jwt.encode(
        {"sub": str(user_id), "exp": expires_at, "type": "access"},
        _secret(),
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> UUID:
    """Validate an access token and return its authenticated user id."""
    try:
        payload = jwt.decode(token, _secret(), algorithms=[ALGORITHM])
        if payload.get("type") != "access":
            raise InvalidTokenError("Token is not an access token.")
        return UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as error:
        raise InvalidTokenError("Access token is invalid or expired.") from error
