from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.saved_filter_repository import SavedFilterRepository
from app.schemas.saved_filter import (
    DEFAULT_SCOPE_TYPE,
    OpportunityFilterPayload,
    SavedFilterCreate,
    SavedFilterListResponse,
    SavedFilterResponse,
    SavedFilterUpdate,
)
from app.services.billing_service import BillingService


class SavedFilterService:
    def __init__(self, session: Session) -> None:
        self.repository = SavedFilterRepository(session)
        self.billing = BillingService(session)

    def list_saved_filters(self, user: User, scope_type: str = DEFAULT_SCOPE_TYPE) -> SavedFilterListResponse:
        saved_filters = self.repository.list_saved_filters(user.id, scope_type)
        return SavedFilterListResponse(
            total=len(saved_filters),
            items=[self._to_response(saved_filter) for saved_filter in saved_filters],
        )

    def get_saved_filter(self, user: User, saved_filter_id: int) -> SavedFilterResponse:
        saved_filter = self.repository.get_saved_filter(saved_filter_id, user.id)
        if saved_filter is None:
            raise ValueError("Saved filter not found")
        return self._to_response(saved_filter)

    def create_saved_filter(self, user: User, payload: SavedFilterCreate) -> SavedFilterResponse:
        current_count = len(self.repository.list_saved_filters(user.id, payload.scope_type))
        self.billing.enforce_feature_limit(user, "saved_filters", current_count)
        return self._to_response(self.repository.create_saved_filter(user.id, payload))

    def update_saved_filter(
        self,
        user: User,
        saved_filter_id: int,
        payload: SavedFilterUpdate,
    ) -> SavedFilterResponse:
        saved_filter = self.repository.get_saved_filter(saved_filter_id, user.id)
        if saved_filter is None:
            raise ValueError("Saved filter not found")
        return self._to_response(self.repository.update_saved_filter(saved_filter, payload))

    def delete_saved_filter(self, user: User, saved_filter_id: int) -> None:
        saved_filter = self.repository.get_saved_filter(saved_filter_id, user.id)
        if saved_filter is None:
            raise ValueError("Saved filter not found")
        self.repository.delete_saved_filter(saved_filter)

    def _to_response(self, saved_filter) -> SavedFilterResponse:
        return SavedFilterResponse(
            id=saved_filter.id,
            name=saved_filter.name,
            scope_type=saved_filter.scope_type,
            filter_json=OpportunityFilterPayload.model_validate(saved_filter.filter_json),
            created_at=saved_filter.created_at,
            updated_at=saved_filter.updated_at,
        )