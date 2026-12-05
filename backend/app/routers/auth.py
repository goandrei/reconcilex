"""Authentication routes."""

import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit import record_audit_event
from app.database import get_db_session
from app.dependencies import get_current_user
from app.models import Membership, MembershipRole, User, Workspace
from app.schemas import AuthenticatedUserResponse, LoginRequest, RegisterRequest, UserResponse
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])


def _workspace_slug(name: str) -> str:
    """Create a readable unique-enough slug; UUID suffix prevents collisions."""
    words = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return words[:90] or "workspace"


@router.post("/register", response_model=AuthenticatedUserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, session: Session = Depends(get_db_session)) -> AuthenticatedUserResponse:
    """Create a user and their first workspace, with that user as administrator."""
    existing_user = session.scalar(select(User).where(User.email == payload.email))
    if existing_user is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with that email already exists.")

    user = User(
        email=payload.email,
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
    )
    session.add(user)
    session.flush()

    workspace = Workspace(name=payload.workspace_name, slug=f"{_workspace_slug(payload.workspace_name)}-{str(user.id)[:8]}")
    session.add(workspace)
    session.flush()

    session.add(Membership(workspace_id=workspace.id, user_id=user.id, role=MembershipRole.ADMIN))
    record_audit_event(
        session,
        workspace_id=workspace.id,
        actor_user_id=user.id,
        event_type="workspace.created",
        entity_type="workspace",
        entity_id=workspace.id,
    )
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Unable to create account.") from error

    return AuthenticatedUserResponse(access_token=create_access_token(user.id), user=UserResponse.model_validate(user))


@router.post("/login", response_model=AuthenticatedUserResponse)
def login(payload: LoginRequest, session: Session = Depends(get_db_session)) -> AuthenticatedUserResponse:
    """Authenticate a user and issue a bearer token."""
    user = session.scalar(select(User).where(User.email == payload.email))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    return AuthenticatedUserResponse(access_token=create_access_token(user.id), user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
def current_user(current: User = Depends(get_current_user)) -> UserResponse:
    """Return the caller's profile."""
    return UserResponse.model_validate(current)
