from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.item_type import ItemType
from app.models.watchlist import Watchlist
from app.models.watchlist_item import WatchlistItem
from app.schemas.watchlist import WatchlistCreate, WatchlistItemCreate, WatchlistUpdate


class WatchlistRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_watchlists(self, owner_user_id: int, scope_type: str) -> list[Watchlist]:
        query = (
            select(Watchlist)
            .where(Watchlist.scope_type == scope_type, Watchlist.owner_user_id == owner_user_id)
            .options(joinedload(Watchlist.items).joinedload(WatchlistItem.item_type))
            .order_by(Watchlist.updated_at.desc(), Watchlist.id.desc())
        )
        return list(self.session.scalars(query).unique().all())

    def get_watchlist(self, watchlist_id: int, owner_user_id: int) -> Watchlist | None:
        query = (
            select(Watchlist)
            .where(Watchlist.id == watchlist_id, Watchlist.owner_user_id == owner_user_id)
            .options(joinedload(Watchlist.items).joinedload(WatchlistItem.item_type))
        )
        return self.session.scalars(query).unique().first()

    def create_watchlist(self, owner_user_id: int, payload: WatchlistCreate) -> Watchlist:
        watchlist = Watchlist(
            owner_user_id=owner_user_id,
            name=payload.name,
            description=payload.description,
            scope_type=payload.scope_type,
        )
        self.session.add(watchlist)
        self._commit()
        return self.get_watchlist(watchlist.id, owner_user_id) or watchlist

    def update_watchlist(self, watchlist: Watchlist, payload: WatchlistUpdate) -> Watchlist:
        if payload.name is not None:
            watchlist.name = payload.name
        if payload.description is not None:
            watchlist.description = payload.description
        if payload.scope_type is not None:
            watchlist.scope_type = payload.scope_type
        self._commit()
        return self.get_watchlist(watchlist.id, watchlist.owner_user_id or 0) or watchlist

    def delete_watchlist(self, watchlist: Watchlist) -> None:
        self.session.delete(watchlist)
        self._commit()

    def get_item_type(self, item_type_id: int) -> ItemType | None:
        return self.session.scalar(select(ItemType).where(ItemType.id == item_type_id))

    def add_watchlist_item(self, watchlist: Watchlist, payload: WatchlistItemCreate) -> WatchlistItem:
        item = self.session.scalar(
            select(WatchlistItem).where(
                WatchlistItem.watchlist_id == watchlist.id,
                WatchlistItem.item_type_id == payload.item_type_id,
            )
        )
        if item is None:
            item = WatchlistItem(
                watchlist_id=watchlist.id,
                item_type_id=payload.item_type_id,
                notes=payload.notes,
            )
            self.session.add(item)
        else:
            item.notes = payload.notes
        self._commit()
        query = (
            select(WatchlistItem)
            .where(WatchlistItem.id == item.id)
            .options(joinedload(WatchlistItem.item_type))
        )
        return self.session.scalars(query).unique().one()

    def get_watchlist_item(self, watchlist_id: int, watchlist_item_id: int) -> WatchlistItem | None:
        query = (
            select(WatchlistItem)
            .where(
                WatchlistItem.id == watchlist_item_id,
                WatchlistItem.watchlist_id == watchlist_id,
            )
            .options(joinedload(WatchlistItem.item_type))
        )
        return self.session.scalars(query).unique().first()

    def delete_watchlist_item(self, watchlist_item: WatchlistItem) -> None:
        self.session.delete(watchlist_item)
        self._commit()

    def _commit(self) -> None:
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise