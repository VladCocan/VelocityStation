from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.watchlist_repository import WatchlistRepository
from app.schemas.watchlist import (
    DEFAULT_SCOPE_TYPE,
    WatchlistCreate,
    WatchlistItemCreate,
    WatchlistItemResponse,
    WatchlistListResponse,
    WatchlistResponse,
    WatchlistUpdate,
)
from app.services.billing_service import BillingService


class WatchlistService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = WatchlistRepository(session)
        self.billing = BillingService(session)

    def list_watchlists(self, user: User, scope_type: str = DEFAULT_SCOPE_TYPE) -> WatchlistListResponse:
        watchlists = self.repository.list_watchlists(user.id, scope_type)
        return WatchlistListResponse(
            total=len(watchlists),
            items=[self._to_watchlist_response(watchlist) for watchlist in watchlists],
        )

    def get_watchlist(self, user: User, watchlist_id: int) -> WatchlistResponse:
        watchlist = self.repository.get_watchlist(watchlist_id, user.id)
        if watchlist is None:
            raise ValueError("Watchlist not found")
        return self._to_watchlist_response(watchlist)

    def create_watchlist(self, user: User, payload: WatchlistCreate) -> WatchlistResponse:
        current_count = len(self.repository.list_watchlists(user.id, payload.scope_type))
        self.billing.enforce_feature_limit(user, "watchlists", current_count)
        return self._to_watchlist_response(self.repository.create_watchlist(user.id, payload))

    def update_watchlist(self, user: User, watchlist_id: int, payload: WatchlistUpdate) -> WatchlistResponse:
        watchlist = self.repository.get_watchlist(watchlist_id, user.id)
        if watchlist is None:
            raise ValueError("Watchlist not found")
        return self._to_watchlist_response(self.repository.update_watchlist(watchlist, payload))

    def delete_watchlist(self, user: User, watchlist_id: int) -> None:
        watchlist = self.repository.get_watchlist(watchlist_id, user.id)
        if watchlist is None:
            raise ValueError("Watchlist not found")
        self.repository.delete_watchlist(watchlist)

    def add_watchlist_item(
        self,
        user: User,
        watchlist_id: int,
        payload: WatchlistItemCreate,
    ) -> WatchlistItemResponse:
        watchlist = self.repository.get_watchlist(watchlist_id, user.id)
        if watchlist is None:
            raise ValueError("Watchlist not found")

        item_type = self.repository.get_item_type(payload.item_type_id)
        if item_type is None:
            raise ValueError("Item type not found")

        item = self.repository.add_watchlist_item(watchlist, payload)
        return self._to_watchlist_item_response(item)

    def delete_watchlist_item(self, user: User, watchlist_id: int, watchlist_item_id: int) -> None:
        watchlist = self.repository.get_watchlist(watchlist_id, user.id)
        if watchlist is None:
            raise ValueError("Watchlist not found")
        watchlist_item = self.repository.get_watchlist_item(watchlist_id, watchlist_item_id)
        if watchlist_item is None:
            raise ValueError("Watchlist item not found")
        self.repository.delete_watchlist_item(watchlist_item)

    def _to_watchlist_response(self, watchlist) -> WatchlistResponse:
        return WatchlistResponse(
            id=watchlist.id,
            name=watchlist.name,
            description=watchlist.description,
            scope_type=watchlist.scope_type,
            created_at=watchlist.created_at,
            updated_at=watchlist.updated_at,
            items=[self._to_watchlist_item_response(item) for item in watchlist.items],
        )

    def _to_watchlist_item_response(self, item) -> WatchlistItemResponse:
        return WatchlistItemResponse(
            id=item.id,
            item_type_id=item.item_type_id,
            eve_type_id=item.item_type.eve_type_id,
            item_name=item.item_type.name,
            group_name=item.item_type.group_name,
            category_name=item.item_type.category_name,
            notes=item.notes,
            created_at=item.created_at,
        )