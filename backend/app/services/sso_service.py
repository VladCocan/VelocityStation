from __future__ import annotations

import base64
import json
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.settings import Settings, get_settings
from app.core.security import SecurityService
from app.models.linked_eve_character import LinkedEveCharacter
from app.models.user import User
from app.schemas.eve_sso import (
    EveSsoConnectResponse,
    EveSsoRefreshStatusResponse,
    LinkedCharacterListResponse,
    LinkedCharacterResponse,
)
from app.services.billing_service import BillingService


class SsoService:
    def __init__(self, session: Session, settings: Settings | None = None) -> None:
        self.session = session
        self.settings = settings or get_settings()
        self.security = SecurityService(self.settings)
        self.billing = BillingService(session, self.settings)

    def get_connect_url(self, user: User) -> EveSsoConnectResponse:
        state = self.security.sign_state({"user_id": user.id, "nonce": user.email})
        if not self.settings.sso_client_id or not self.settings.sso_client_secret:
            if self.settings.character_sync_provider != "mock":
                raise ValueError("EVE SSO is not configured")
            query = urlencode({"code": "mock-link", "state": state})
            return EveSsoConnectResponse(
                authorize_url=f"{self.settings.sso_redirect_uri}?{query}",
                provider="mock-eve-sso",
            )

        query = urlencode(
            {
                "response_type": "code",
                "redirect_uri": self.settings.sso_redirect_uri,
                "client_id": self.settings.sso_client_id,
                "scope": " ".join(self.settings.parsed_sso_scopes()),
                "state": state,
            }
        )
        return EveSsoConnectResponse(authorize_url=f"{self.settings.sso_authorize_url}?{query}")

    def handle_callback(self, code: str, state: str) -> str:
        state_payload = self.security.verify_state(state)
        user_id = int(state_payload["user_id"])
        user = self.session.scalar(select(User).where(User.id == user_id))
        if user is None:
            raise ValueError("User not found for SSO callback")

        if code == "mock-link":
            token_payload = self._build_mock_token_payload(user)
        else:
            token_payload = self._exchange_code_for_tokens(code)
        identity = self._extract_identity(token_payload)
        character_id = identity["character_id"]
        character_name = identity["character_name"]
        if character_id <= 0 or not character_name:
            raise ValueError("EVE SSO callback did not include character identity")

        linked_character = self.session.scalar(
            select(LinkedEveCharacter).where(LinkedEveCharacter.character_id == character_id)
        )
        expires_in = int(token_payload.get("expires_in", 0))
        expires_at = datetime.now(UTC) + timedelta(seconds=expires_in) if expires_in else None
        if linked_character is None:
            current_count = len(self.list_linked_characters(user).items)
            replaceable_character = self._find_replaceable_mock_character(user)
            if replaceable_character is None:
                self.billing.enforce_feature_limit(user, "linked_characters", current_count)
                linked_character = LinkedEveCharacter(user_id=user.id, character_id=character_id)
                self.session.add(linked_character)
            else:
                linked_character = replaceable_character

            linked_character.user_id = user.id
            linked_character.character_id = character_id
            linked_character.character_name = character_name
            linked_character.corporation_name = identity.get("corporation_name")
            linked_character.scopes = ",".join(identity.get("scopes", self.settings.parsed_sso_scopes()))
            linked_character.access_token_encrypted = self.security.encrypt_value(token_payload["access_token"])
            linked_character.refresh_token_encrypted = (
                self.security.encrypt_value(token_payload["refresh_token"])
                if token_payload.get("refresh_token")
                else None
            )
            linked_character.access_token_expires_at = expires_at
            linked_character.is_active = True
        else:
            linked_character.user_id = user.id
            linked_character.character_name = character_name
            linked_character.corporation_name = identity.get("corporation_name")
            linked_character.scopes = ",".join(identity.get("scopes", self.settings.parsed_sso_scopes()))
            linked_character.access_token_encrypted = self.security.encrypt_value(token_payload["access_token"])
            linked_character.refresh_token_encrypted = (
                self.security.encrypt_value(token_payload["refresh_token"])
                if token_payload.get("refresh_token")
                else linked_character.refresh_token_encrypted
            )
            linked_character.access_token_expires_at = expires_at
            linked_character.is_active = True

        self.session.commit()
        return f"{self.settings.frontend_base_url}/dashboard?eve_linked=1"

    def _build_mock_token_payload(self, user: User) -> dict[str, object]:
        character_id = 90000000 + user.id
        display_name = user.display_name.strip() if user.display_name else user.email.split("@")[0]
        character_name = f"{display_name.title()} Trader"
        return {
            "access_token": f"mock-access-token-{user.id}",
            "refresh_token": f"mock-refresh-token-{user.id}",
            "expires_in": 3600,
            "character_id": character_id,
            "character_name": character_name,
            "corporation_name": "Velocity Station Logistics",
            "scopes": self.settings.parsed_sso_scopes(),
        }

    def _find_replaceable_mock_character(self, user: User) -> LinkedEveCharacter | None:
        characters = list(
            self.session.scalars(
                select(LinkedEveCharacter)
                .where(LinkedEveCharacter.user_id == user.id)
                .order_by(LinkedEveCharacter.created_at.asc(), LinkedEveCharacter.id.asc())
            ).all()
        )
        for character in characters:
            if self._is_mock_character(character):
                return character
        return None

    def _is_mock_character(self, linked_character: LinkedEveCharacter) -> bool:
        try:
            access_token = self.security.decrypt_value(linked_character.access_token_encrypted)
        except ValueError:
            return False
        return access_token.startswith("mock-access-token-")

    def list_linked_characters(self, user: User) -> LinkedCharacterListResponse:
        characters = list(
            self.session.scalars(
                select(LinkedEveCharacter)
                .where(LinkedEveCharacter.user_id == user.id)
                .order_by(LinkedEveCharacter.created_at.desc())
            ).all()
        )
        return LinkedCharacterListResponse(
            total=len(characters),
            items=[self._to_response(character) for character in characters],
        )

    def unlink_character(self, user: User, linked_character_id: int) -> None:
        linked_character = self.session.scalar(
            select(LinkedEveCharacter).where(
                LinkedEveCharacter.id == linked_character_id,
                LinkedEveCharacter.user_id == user.id,
            )
        )
        if linked_character is None:
            raise ValueError("Linked character not found")
        self.session.delete(linked_character)
        self.session.commit()

    def get_refresh_status(self, user: User, linked_character_id: int) -> EveSsoRefreshStatusResponse:
        linked_character = self.session.scalar(
            select(LinkedEveCharacter).where(
                LinkedEveCharacter.id == linked_character_id,
                LinkedEveCharacter.user_id == user.id,
            )
        )
        if linked_character is None:
            raise ValueError("Linked character not found")
        expires_at = linked_character.access_token_expires_at
        healthy = expires_at is None or expires_at > datetime.now(UTC)
        return EveSsoRefreshStatusResponse(
            linked_character_id=linked_character.id,
            token_healthy=healthy,
            expires_at=expires_at,
        )

    def refresh_access_token(self, linked_character: LinkedEveCharacter) -> str:
        refresh_token = (
            self.security.decrypt_value(linked_character.refresh_token_encrypted)
            if linked_character.refresh_token_encrypted
            else None
        )
        if not refresh_token:
            raise ValueError("Refresh token is unavailable for this character")

        response = httpx.post(
            self.settings.sso_token_url,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": self.settings.sso_client_id,
                "client_secret": self.settings.sso_client_secret,
            },
            timeout=self.settings.esi_timeout_seconds,
            headers={"User-Agent": self.settings.esi_user_agent},
        )
        response.raise_for_status()
        payload = response.json()
        linked_character.access_token_encrypted = self.security.encrypt_value(payload["access_token"])
        if payload.get("refresh_token"):
            linked_character.refresh_token_encrypted = self.security.encrypt_value(payload["refresh_token"])
        expires_in = int(payload.get("expires_in", 0))
        linked_character.access_token_expires_at = (
            datetime.now(UTC) + timedelta(seconds=expires_in) if expires_in else None
        )
        self.session.commit()
        return self.security.decrypt_value(linked_character.access_token_encrypted)

    def _exchange_code_for_tokens(self, code: str) -> dict[str, object]:
        response = httpx.post(
            self.settings.sso_token_url,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.settings.sso_redirect_uri,
                "client_id": self.settings.sso_client_id,
                "client_secret": self.settings.sso_client_secret,
            },
            timeout=self.settings.esi_timeout_seconds,
            headers={"User-Agent": self.settings.esi_user_agent},
        )
        response.raise_for_status()
        return response.json()

    def _extract_identity(self, token_payload: dict[str, object]) -> dict[str, object]:
        explicit_character_id = int(token_payload.get("character_id") or 0)
        explicit_character_name = token_payload.get("character_name")
        if explicit_character_id > 0 and explicit_character_name:
            return {
                "character_id": explicit_character_id,
                "character_name": explicit_character_name,
                "corporation_name": token_payload.get("corporation_name"),
                "scopes": token_payload.get("scopes", self.settings.parsed_sso_scopes()),
            }

        access_token = token_payload.get("access_token")
        if not isinstance(access_token, str) or access_token.count(".") < 2:
            return {"character_id": explicit_character_id, "character_name": explicit_character_name}

        payload_segment = access_token.split(".")[1]
        payload_segment += "=" * (-len(payload_segment) % 4)
        decoded_payload = json.loads(base64.urlsafe_b64decode(payload_segment.encode()).decode())
        subject = str(decoded_payload.get("sub") or "")
        digits = "".join(character for character in subject if character.isdigit())
        scopes = decoded_payload.get("scp") or decoded_payload.get("scopes") or self.settings.parsed_sso_scopes()
        if isinstance(scopes, str):
            scopes = [scope for scope in scopes.split(" ") if scope]
        return {
            "character_id": int(digits or 0),
            "character_name": decoded_payload.get("name") or explicit_character_name,
            "corporation_name": decoded_payload.get("corporation_name") or token_payload.get("corporation_name"),
            "scopes": scopes,
        }

    def _to_response(self, linked_character: LinkedEveCharacter) -> LinkedCharacterResponse:
        return LinkedCharacterResponse(
            id=linked_character.id,
            character_id=linked_character.character_id,
            character_name=linked_character.character_name,
            corporation_name=linked_character.corporation_name,
            scopes=[scope for scope in linked_character.scopes.split(",") if scope],
            access_token_expires_at=linked_character.access_token_expires_at,
            is_active=linked_character.is_active,
            created_at=linked_character.created_at,
        )