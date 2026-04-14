from __future__ import annotations

from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.models.user import User
from app.services.auth_service import AuthService


def get_session_token(
    authorization: str | None = Header(default=None),
    vs_session_token: str | None = Cookie(default=None),
) -> str | None:
    if authorization and authorization.startswith("Bearer "):
        return authorization.removeprefix("Bearer ").strip()
    return vs_session_token


def get_current_user(
    session: Session = Depends(get_db_session),
    session_token: str | None = Depends(get_session_token),
) -> User:
    user = AuthService(session).get_current_user(session_token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return user


def get_admin_user(user: User = Depends(get_current_user)) -> User:
    if not user.is_in_group("admins"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user