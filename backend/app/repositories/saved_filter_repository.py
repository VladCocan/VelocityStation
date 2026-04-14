from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.saved_filter import SavedFilter
from app.schemas.saved_filter import SavedFilterCreate, SavedFilterUpdate


class SavedFilterRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_saved_filters(self, owner_user_id: int, scope_type: str) -> list[SavedFilter]:
        query = (
            select(SavedFilter)
            .where(SavedFilter.scope_type == scope_type, SavedFilter.owner_user_id == owner_user_id)
            .order_by(SavedFilter.updated_at.desc(), SavedFilter.id.desc())
        )
        return list(self.session.scalars(query).all())

    def get_saved_filter(self, saved_filter_id: int, owner_user_id: int) -> SavedFilter | None:
        return self.session.scalar(
            select(SavedFilter).where(
                SavedFilter.id == saved_filter_id,
                SavedFilter.owner_user_id == owner_user_id,
            )
        )

    def create_saved_filter(self, owner_user_id: int, payload: SavedFilterCreate) -> SavedFilter:
        saved_filter = SavedFilter(
            owner_user_id=owner_user_id,
            name=payload.name,
            scope_type=payload.scope_type,
            filter_json=payload.filter_json.model_dump(mode="json", exclude_none=True),
        )
        self.session.add(saved_filter)
        self._commit()
        return self.get_saved_filter(saved_filter.id, owner_user_id) or saved_filter

    def update_saved_filter(self, saved_filter: SavedFilter, payload: SavedFilterUpdate) -> SavedFilter:
        if payload.name is not None:
            saved_filter.name = payload.name
        if payload.scope_type is not None:
            saved_filter.scope_type = payload.scope_type
        if payload.filter_json is not None:
            saved_filter.filter_json = payload.filter_json.model_dump(mode="json", exclude_none=True)
        self._commit()
        return self.get_saved_filter(saved_filter.id, saved_filter.owner_user_id or 0) or saved_filter

    def delete_saved_filter(self, saved_filter: SavedFilter) -> None:
        self.session.delete(saved_filter)
        self._commit()

    def _commit(self) -> None:
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise