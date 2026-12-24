"""Signing in."""

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict

from commerceflow.api.dependencies import CurrentUser, SessionDep
from commerceflow.api.envelope import Envelope, wrap
from commerceflow.core.config import get_settings
from commerceflow.domains.identity.sign_in import sign_in

router = APIRouter(prefix="/auth", tags=["auth"])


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


def _caller_address(request: Request) -> str:
    """Return where a request comes from, trusting a proxy only when told to."""
    header = get_settings().client_address_header
    direct = request.client.host if request.client else "unknown"
    return request.headers.get(header, direct) if header else direct


@router.post("/login", response_model=Envelope[Token])
def login(credentials: LoginRequest, request: Request, session: SessionDep) -> dict[str, Any]:
    """Exchange an email and password for a token."""
    token = sign_in(session, credentials.email, credentials.password, _caller_address(request))
    return wrap(Token(access_token=token))


@router.get("/me", response_model=Envelope[UserView])
def read_current_user(user: CurrentUser) -> dict[str, Any]:
    """Return who is signed in."""
    return wrap(user)
