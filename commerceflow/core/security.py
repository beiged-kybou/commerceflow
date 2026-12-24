"""Password hashing, login tokens and webhook signatures."""

import base64
import hashlib
import hmac
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from commerceflow.core.config import get_settings
from commerceflow.core.errors import AuthenticationError

TOKEN_ALGORITHM = "HS256"
_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Return a salted Argon2 hash that is safe to store."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Tell whether a password matches its stored hash."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def create_access_token(user_id: str) -> str:
    """Create a signed token that identifies a user until it expires."""
    settings = get_settings()
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.access_token_minutes)
    return jwt.encode(
        {"sub": user_id, "exp": expires_at}, settings.jwt_secret, algorithm=TOKEN_ALGORITHM
    )


def read_access_token(token: str) -> str:
    """Return the user id inside a valid token."""
    try:
        claims = jwt.decode(token, get_settings().jwt_secret, algorithms=[TOKEN_ALGORITHM])
        return str(claims["sub"])
    except (jwt.InvalidTokenError, KeyError) as error:
        raise AuthenticationError("invalid_token", "Sign in again to continue.") from error


def sign_payload(secret: str, body: bytes) -> str:
    """Return the base64 HMAC-SHA256 signature of a request body."""
    return base64.b64encode(hmac.new(secret.encode(), body, hashlib.sha256).digest()).decode()


def signature_matches(secret: str, body: bytes, signature: str) -> bool:
    """Compare signatures in constant time; an unset secret never matches."""
    if not secret:
        return False
    return hmac.compare_digest(sign_payload(secret, body).encode(), signature.encode())
