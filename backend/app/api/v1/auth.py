from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_session_token
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    AuthStatusResponse,
    ChangePasswordRequest,
    UserLoginRequest,
    UserRegistrationRequest,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegistrationRequest,
    session: Session = Depends(get_db_session),
) -> AuthResponse:
    try:
        return AuthService(session).register(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/login", response_model=AuthResponse)
def login(
    payload: UserLoginRequest,
    session: Session = Depends(get_db_session),
) -> AuthResponse:
    try:
        return AuthService(session).login(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    session: Session = Depends(get_db_session),
    session_token: str | None = Depends(get_session_token),
) -> Response:
    if session_token:
        AuthService(session).logout(session_token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=AuthStatusResponse)
def me(
    session: Session = Depends(get_db_session),
    session_token: str | None = Depends(get_session_token),
) -> AuthStatusResponse:
    return AuthService(session).get_auth_status(session_token)


@router.post("/change-password", response_model=UserResponse)
def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> UserResponse:
    try:
        return AuthService(session).change_password(user, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/onboarding-complete", response_model=UserResponse)
def onboarding_complete(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> UserResponse:
    return AuthService(session).mark_onboarding_complete(user)