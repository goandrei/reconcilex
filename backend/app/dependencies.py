"""Authentication and workspace authorization dependencies."""

from collections.abc import Callable
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db_session
from app.models import Membership, MembershipRole, User
from app.security import InvalidTokenError, decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_db_session),
) -> User:
    """Return the active user represented by a valid bearer token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication is required.")
    try:
        user_id = decode_access_token(credentials.credentials)
    except InvalidTokenError as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(error)) from error

    user = session.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is unavailable.")
    return user


def get_workspace_membership(
    workspace_id: UUID,
    current_user: User,
    session: Session,
) -> Membership:
    """Resolve the caller's membership, rejecting cross-workspace access."""
    membership = session.scalar(
        select(Membership).where(
            Membership.workspace_id == workspace_id,
            Membership.user_id == current_user.id,
        )
    )
    if membership is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Workspace access is denied.")
    return membership


def require_workspace_roles(*roles: MembershipRole) -> Callable:
    """Create a dependency requiring one of the supplied workspace roles."""

    def authorize(
        workspace_id: UUID,
        current_user: User = Depends(get_current_user),
        session: Session = Depends(get_db_session),
    ) -> Membership:
        membership = get_workspace_membership(workspace_id, current_user, session)
        if membership.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient workspace role.")
        return membership

    return authorize
