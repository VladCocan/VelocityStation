from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import httpx
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.config.settings import Settings, get_settings
from app.core.security import SecurityService
from app.models.character_asset import CharacterAsset
from app.models.character_market_order import CharacterMarketOrder
from app.models.character_wallet_snapshot import CharacterWalletSnapshot
from app.models.item_type import ItemType
from app.models.linked_eve_character import LinkedEveCharacter
from app.models.user import User
from app.schemas.character import (
    CharacterSyncResponse,
    CharacterTradingContextSummary,
)
from app.services.sso_service import SsoService


class CharacterService:
    def __init__(self, session: Session, settings: Settings | None = None) -> None:
        self.session = session
        self.settings = settings or get_settings()
        self.security = SecurityService(self.settings)
        self.sso = SsoService(session, self.settings)

    def sync_wallet(self, user: User, linked_character_id: int | None = None) -> list[CharacterSyncResponse]:
        characters = self._get_user_characters(user, linked_character_id)
        responses: list[CharacterSyncResponse] = []
        for linked_character in characters:
            wallet_balance = self._fetch_wallet_balance(linked_character)
            self.session.add(
                CharacterWalletSnapshot(
                    linked_character_id=linked_character.id,
                    wallet_balance=wallet_balance,
                )
            )
            self.session.commit()
            responses.append(
                CharacterSyncResponse(
                    linked_character_id=linked_character.id,
                    records_synced=1,
                    synced_at=datetime.now(UTC),
                )
            )
        return responses

    def sync_orders(self, user: User, linked_character_id: int | None = None) -> list[CharacterSyncResponse]:
        characters = self._get_user_characters(user, linked_character_id)
        responses: list[CharacterSyncResponse] = []
        for linked_character in characters:
            orders = self._fetch_orders(linked_character)
            self.session.execute(
                delete(CharacterMarketOrder).where(
                    CharacterMarketOrder.linked_character_id == linked_character.id
                )
            )
            for order in orders:
                item_type_id = self._resolve_item_type_id(order.get("type_id"))
                self.session.add(
                    CharacterMarketOrder(
                        linked_character_id=linked_character.id,
                        eve_order_id=int(order["order_id"]),
                        item_type_id=item_type_id,
                        location_name=order.get("location_name", "Unknown location"),
                        order_type=order.get("order_type", "sell"),
                        price=Decimal(str(order.get("price", "0"))),
                        volume_total=int(order.get("volume_total", 0)),
                        volume_remain=int(order.get("volume_remain", 0)),
                        is_active=bool(order.get("is_active", True)),
                        issued_at=self._parse_datetime(order.get("issued_at")),
                    )
                )
            self.session.commit()
            responses.append(
                CharacterSyncResponse(
                    linked_character_id=linked_character.id,
                    records_synced=len(orders),
                    synced_at=datetime.now(UTC),
                )
            )
        return responses

    def sync_assets(self, user: User, linked_character_id: int | None = None) -> list[CharacterSyncResponse]:
        characters = self._get_user_characters(user, linked_character_id)
        responses: list[CharacterSyncResponse] = []
        for linked_character in characters:
            assets = self._fetch_assets(linked_character)
            self.session.execute(
                delete(CharacterAsset).where(CharacterAsset.linked_character_id == linked_character.id)
            )
            for asset in assets:
                item_type_id = self._resolve_item_type_id(asset.get("type_id"))
                self.session.add(
                    CharacterAsset(
                        linked_character_id=linked_character.id,
                        eve_item_id=int(asset["item_id"]),
                        item_type_id=item_type_id,
                        item_name=asset.get("item_name", "Unknown item"),
                        location_name=asset.get("location_name"),
                        quantity=int(asset.get("quantity", 0)),
                        estimated_unit_price=Decimal(str(asset.get("estimated_unit_price", "0"))),
                        is_trade_relevant=bool(asset.get("is_trade_relevant", True)),
                    )
                )
            self.session.commit()
            responses.append(
                CharacterSyncResponse(
                    linked_character_id=linked_character.id,
                    records_synced=len(assets),
                    synced_at=datetime.now(UTC),
                )
            )
        return responses

    def get_trading_context(self, user: User) -> CharacterTradingContextSummary:
        characters = self._get_user_characters(user, None)
        total_wallet_balance = Decimal("0")
        last_wallet_sync_at = None
        last_orders_sync_at = None
        last_assets_sync_at = None
        active_order_count = 0
        trade_relevant_asset_count = 0

        for linked_character in characters:
            wallet_snapshot = self.session.scalar(
                select(CharacterWalletSnapshot)
                .where(CharacterWalletSnapshot.linked_character_id == linked_character.id)
                .order_by(CharacterWalletSnapshot.captured_at.desc())
            )
            if wallet_snapshot is not None:
                total_wallet_balance += wallet_snapshot.wallet_balance
                if last_wallet_sync_at is None or wallet_snapshot.captured_at > last_wallet_sync_at:
                    last_wallet_sync_at = wallet_snapshot.captured_at

            active_order_count += self.session.scalar(
                select(func.count())
                .select_from(CharacterMarketOrder)
                .where(
                    CharacterMarketOrder.linked_character_id == linked_character.id,
                    CharacterMarketOrder.is_active.is_(True),
                )
            ) or 0
            latest_order_sync = self.session.scalar(
                select(func.max(CharacterMarketOrder.synced_at)).where(
                    CharacterMarketOrder.linked_character_id == linked_character.id
                )
            )
            if latest_order_sync and (last_orders_sync_at is None or latest_order_sync > last_orders_sync_at):
                last_orders_sync_at = latest_order_sync

            trade_relevant_asset_count += self.session.scalar(
                select(func.count())
                .select_from(CharacterAsset)
                .where(
                    CharacterAsset.linked_character_id == linked_character.id,
                    CharacterAsset.is_trade_relevant.is_(True),
                )
            ) or 0
            latest_asset_sync = self.session.scalar(
                select(func.max(CharacterAsset.synced_at)).where(
                    CharacterAsset.linked_character_id == linked_character.id
                )
            )
            if latest_asset_sync and (last_assets_sync_at is None or latest_asset_sync > last_assets_sync_at):
                last_assets_sync_at = latest_asset_sync

        return CharacterTradingContextSummary(
            linked_characters=len(characters),
            total_wallet_balance=total_wallet_balance,
            active_order_count=active_order_count,
            trade_relevant_asset_count=trade_relevant_asset_count,
            synced_character_names=[character.character_name for character in characters],
            last_wallet_sync_at=last_wallet_sync_at,
            last_orders_sync_at=last_orders_sync_at,
            last_assets_sync_at=last_assets_sync_at,
        )

    def _get_user_characters(self, user: User, linked_character_id: int | None) -> list[LinkedEveCharacter]:
        query = select(LinkedEveCharacter).where(LinkedEveCharacter.user_id == user.id)
        if linked_character_id is not None:
            query = query.where(LinkedEveCharacter.id == linked_character_id)
        characters = list(self.session.scalars(query).all())
        if not characters:
            raise ValueError("No linked characters available")
        return characters

    def _fetch_wallet_balance(self, linked_character: LinkedEveCharacter) -> Decimal:
        if self.settings.character_sync_provider == "mock":
            return Decimal(str(500_000_000 + linked_character.character_id % 25_000_000))

        access_token = self._access_token(linked_character)
        response = httpx.get(
            f"{self.settings.esi_base_url}/characters/{linked_character.character_id}/wallet/",
            timeout=self.settings.esi_timeout_seconds,
            headers={
                "Authorization": f"Bearer {access_token}",
                "User-Agent": self.settings.esi_user_agent,
            },
        )
        response.raise_for_status()
        return Decimal(str(response.json()))

    def _fetch_orders(self, linked_character: LinkedEveCharacter) -> list[dict[str, object]]:
        if self.settings.character_sync_provider == "mock":
            return [
                {
                    "order_id": linked_character.character_id * 1000 + 1,
                    "type_id": 34,
                    "location_name": "Jita 4-4",
                    "order_type": "sell",
                    "price": "5.25",
                    "volume_total": 250000,
                    "volume_remain": 150000,
                    "is_active": True,
                    "issued_at": datetime.now(UTC).isoformat(),
                }
            ]

        access_token = self._access_token(linked_character)
        response = httpx.get(
            f"{self.settings.esi_base_url}/characters/{linked_character.character_id}/orders/",
            timeout=self.settings.esi_timeout_seconds,
            headers={
                "Authorization": f"Bearer {access_token}",
                "User-Agent": self.settings.esi_user_agent,
            },
        )
        response.raise_for_status()
        return response.json()

    def _fetch_assets(self, linked_character: LinkedEveCharacter) -> list[dict[str, object]]:
        if self.settings.character_sync_provider == "mock":
            return [
                {
                    "item_id": linked_character.character_id * 1000 + 501,
                    "type_id": 34,
                    "item_name": "Tritanium",
                    "location_name": "Jita 4-4",
                    "quantity": 800000,
                    "estimated_unit_price": "4.95",
                    "is_trade_relevant": True,
                }
            ]

        access_token = self._access_token(linked_character)
        response = httpx.get(
            f"{self.settings.esi_base_url}/characters/{linked_character.character_id}/assets/",
            timeout=self.settings.esi_timeout_seconds,
            headers={
                "Authorization": f"Bearer {access_token}",
                "User-Agent": self.settings.esi_user_agent,
            },
        )
        response.raise_for_status()
        return response.json()

    def _access_token(self, linked_character: LinkedEveCharacter) -> str:
        if (
            linked_character.access_token_expires_at is not None
            and linked_character.access_token_expires_at <= datetime.now(UTC)
        ):
            return self.sso.refresh_access_token(linked_character)
        return self.security.decrypt_value(linked_character.access_token_encrypted)

    def _resolve_item_type_id(self, eve_type_id: int | None) -> int | None:
        if eve_type_id is None:
            return None
        item_type = self.session.scalar(select(ItemType).where(ItemType.eve_type_id == eve_type_id))
        return item_type.id if item_type is not None else None

    def _parse_datetime(self, raw_value: object) -> datetime | None:
        if not isinstance(raw_value, str) or not raw_value:
            return None
        return datetime.fromisoformat(raw_value.replace("Z", "+00:00"))