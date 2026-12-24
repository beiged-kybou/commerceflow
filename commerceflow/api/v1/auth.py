"""Signing in."""

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from commerceflow.api.dependencies import CurrentUser, SessionDep
from commerceflow.api.envelope import Envelope, wrap
from commerceflow.core.contacts import normalize_email
from commerceflow.core.errors import AuthenticationError
from commerceflow.core.security import create_access_token, hash_password, verify_password
from commerceflow.models import User

router = APIRouter(prefix="/auth", tags=["auth"])

# Checked when the email is unknown, so that both failures take equally long.
DUMMY_HASH = hash_password("no-such-user")


class LoginRequest(BaseModel):
    """Email and password."""

    email: str
    password: str


class Token(BaseModel):
    """A token to send as ``Authorization: Bearer <token>``."""

    access_token: str


class UserView(BaseModel):
    """The signed-in user."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    display_name: str
    role: str


@router.post("/login", response_model=Envelope[Token])
def login(credentials: LoginRequest, session: SessionDep) -> dict[str, Any]:
    """Exchange an email and password for a token."""
    user = session.scalar(select(User).where(User.email == normalize_email(credentials.email)))
    password_ok = verify_password(credentials.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not password_ok or not user.is_active:
        raise AuthenticationError("wrong_credentials", "The email or password is not correct.")
    return wrap(Token(access_token=create_access_token(user.id)))


@router.get("/me", response_model=Envelope[UserView])
def read_current_user(user: CurrentUser) -> dict[str, Any]:
    """Return who is signed in."""
    return wrap(user)
