from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta

from cryptography.fernet import Fernet, InvalidToken

from app.config.settings import Settings, get_settings


class SecurityService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._fernet = Fernet(self.settings.data_encryption_key.encode("utf-8"))

    def hash_password(self, password: str) -> str:
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            self.settings.auth_password_iterations,
        )
        return "pbkdf2_sha256${iterations}${salt}${digest}".format(
            iterations=self.settings.auth_password_iterations,
            salt=base64.urlsafe_b64encode(salt).decode("utf-8"),
            digest=base64.urlsafe_b64encode(digest).decode("utf-8"),
        )

    def verify_password(self, password: str, stored_hash: str) -> bool:
        algorithm, iterations, encoded_salt, encoded_digest = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        salt = base64.urlsafe_b64decode(encoded_salt.encode("utf-8"))
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            int(iterations),
        )
        expected_digest = base64.urlsafe_b64decode(encoded_digest.encode("utf-8"))
        return hmac.compare_digest(digest, expected_digest)

    def generate_session_token(self) -> str:
        return f"vs_{secrets.token_urlsafe(32)}"

    def hash_token(self, token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def encrypt_value(self, value: str) -> str:
        return self._fernet.encrypt(value.encode("utf-8")).decode("utf-8")

    def decrypt_value(self, value: str) -> str:
        try:
            return self._fernet.decrypt(value.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Encrypted value could not be decrypted") from exc

    def sign_state(self, payload: dict[str, object], ttl_minutes: int = 10) -> str:
        expires_at = datetime.now(UTC) + timedelta(minutes=ttl_minutes)
        envelope = {**payload, "exp": expires_at.isoformat()}
        raw_payload = json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode("utf-8")
        signature = hmac.new(
            self.settings.app_secret_key.encode("utf-8"),
            raw_payload,
            hashlib.sha256,
        ).hexdigest()
        encoded_payload = base64.urlsafe_b64encode(raw_payload).decode("utf-8")
        return f"{encoded_payload}.{signature}"

    def verify_state(self, token: str) -> dict[str, object]:
        encoded_payload, provided_signature = token.split(".", 1)
        raw_payload = base64.urlsafe_b64decode(encoded_payload.encode("utf-8"))
        expected_signature = hmac.new(
            self.settings.app_secret_key.encode("utf-8"),
            raw_payload,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(provided_signature, expected_signature):
            raise ValueError("Invalid state signature")

        payload = json.loads(raw_payload.decode("utf-8"))
        expires_at = datetime.fromisoformat(payload["exp"])
        if expires_at < datetime.now(UTC):
            raise ValueError("State token expired")
        payload.pop("exp", None)
        return payload