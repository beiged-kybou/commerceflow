"""Values that routes ask for: a session, the signed-in user, paging."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from commerceflow.core.errors import AuthenticationError, PermissionDeniedError
from commerceflow.core.security import read_access_token
from commerceflow.db.session import session_per_request
from commerceflow.models import Role, User

# "function" scope commits before the response is sent, so a success is never false.
SessionDep = Annotated[Session, Depends(session_per_request, scope="function")]
BearerDep = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]


def current_user(session: SessionDep, credentials: BearerDep) -> User:
    """Return the active user who owns the bearer token."""
    if credentials is None:
        raise AuthenticationError("not_signed_in", "Sign in to continue.")
    user = session.get(User, read_access_token(credentials.credentials))
    if user is None or not user.is_active:
        raise AuthenticationError("not_signed_in", "This account cannot sign in.")
    return user


def require_role(*allowed: Role) -> Callable[[User], User]:
    """Create a dependency that only lets the given roles through."""

    def check_role(user: Annotated[User, Depends(current_user)]) -> User:
        """Return the user, or refuse when their role is not allowed."""
        if user.role not in allowed:
            raise PermissionDeniedError("not_allowed", "Your role does not allow this.")
        return user

    return check_role


CurrentUser = Annotated[User, Depends(current_user)]
# Handles customers, orders, leads and tasks.
StaffUser = Annotated[User, Depends(require_role(Role.ADMIN, Role.MANAGER, Role.AGENT))]
# Changes the catalogue and imports files.
ManagerUser = Annotated[User, Depends(require_role(Role.ADMIN, Role.MANAGER))]
# Operates the system: events, replays, audit.
AdminUser = Annotated[User, Depends(require_role(Role.ADMIN))]


@dataclass(frozen=True)
class Paging:
    """Which slice of a list to return."""

    limit: Annotated[int, Query(ge=1, le=100)] = 25
    offset: Annotated[int, Query(ge=0)] = 0


PagingDep = Annotated[Paging, Depends()]
