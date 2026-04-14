from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.settings import Settings, get_settings
from app.core.security import SecurityService
from app.models.notification_preference import NotificationPreference
from app.models.user import User
from app.models.user_session import UserSession
from app.schemas.auth import (
    AuthResponse,
    AuthStatusResponse,
    ChangePasswordRequest,
    SessionResponse,
    UserLoginRequest,
    UserRegistrationRequest,
    UserResponse,
)
from app.services.billing_service import BillingService


class AuthService:
    def __init__(self, session: Session, settings: Settings | None = None) -> None:
        self.session = session
        self.settings = settings or get_settings()
        self.security = SecurityService(self.settings)
        self.billing = BillingService(session, self.settings)

    def register(self, payload: UserRegistrationRequest) -> AuthResponse:
        existing_user = self.session.scalar(select(User).where(User.email == payload.email.lower()))
        if existing_user is not None:
            raise ValueError("A user with this email already exists")

        user = User(
            email=payload.email.lower(),
            password_hash=self.security.hash_password(payload.password),
            display_name=payload.display_name,
            is_active=True,
        )
        self.session.add(user)
        self.session.flush()

        self.session.add(NotificationPreference(user_id=user.id))
        self.billing.bootstrap_user(user)
        session = self._create_session(user)
        self.session.commit()
        return self._build_auth_response(user, session)

    def login(self, payload: UserLoginRequest) -> AuthResponse:
        user = self.session.scalar(select(User).where(User.email == payload.email.lower()))
        if user is None or not self.security.verify_password(payload.password, user.password_hash):
            raise ValueError("Invalid credentials")
        if not user.is_active:
            raise ValueError("User account is inactive")

        session = self._create_session(user)
        self.session.commit()
        return self._build_auth_response(user, session)

    def logout(self, session_token: str) -> None:
        session_hash = self.security.hash_token(session_token)
        session_row = self.session.scalar(
            select(UserSession).where(UserSession.session_token_hash == session_hash)
        )
        if session_row is None:
            return
        self.session.delete(session_row)
        self.session.commit()

    def get_current_user(self, session_token: str | None) -> User | None:
        if not session_token:
            return None
        session_hash = self.security.hash_token(session_token)
        session_row = self.session.scalar(
            select(UserSession)
            .where(UserSession.session_token_hash == session_hash)
            .order_by(UserSession.id.desc())
        )
        if session_row is None or session_row.expires_at < datetime.now(UTC):
            return None
        session_row.last_seen_at = datetime.now(UTC)
        self.session.commit()
        return self.session.scalar(select(User).where(User.id == session_row.user_id))

    def get_auth_status(self, session_token: str | None) -> AuthStatusResponse:
        user = self.get_current_user(session_token)
        if user is None:
            return AuthStatusResponse(authenticated=False, user=None)
        return AuthStatusResponse(authenticated=True, user=self._to_user_response(user))

    def change_password(self, user: User, payload: ChangePasswordRequest) -> UserResponse:
        if not self.security.verify_password(payload.current_password, user.password_hash):
            raise ValueError("Current password is incorrect")
        user.password_hash = self.security.hash_password(payload.new_password)
        self.session.commit()
        return self._to_user_response(user)

    def mark_onboarding_complete(self, user: User) -> UserResponse:
        user.onboarding_completed = True
        self.session.commit()
        return self._to_user_response(user)

    def _create_session(self, user: User) -> tuple[UserSession, str]:
        session_token = self.security.generate_session_token()
        expires_at = datetime.now(UTC) + timedelta(hours=self.settings.auth_session_ttl_hours)
        session_row = UserSession(
            user_id=user.id,
            session_token_hash=self.security.hash_token(session_token),
            expires_at=expires_at,
        )
        self.session.add(session_row)
        return session_row, session_token

    def _build_auth_response(self, user: User, session_data: tuple[UserSession, str]) -> AuthResponse:
        session_row, session_token = session_data
        return AuthResponse(
            user=self._to_user_response(user),
            session=SessionResponse(session_token=session_token, expires_at=session_row.expires_at),
        )

    def _to_user_response(self, user: User) -> UserResponse:
        return UserResponse(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            groups=user.parsed_groups(),
            is_admin=user.is_in_group("admins"),
            is_active=user.is_active,
            onboarding_completed=user.onboarding_completed,
            created_at=user.created_at,
        )