from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.saved_filter import (
    SavedFilterCreate,
    SavedFilterListResponse,
    SavedFilterResponse,
    SavedFilterUpdate,
)
from app.services.saved_filter_service import SavedFilterService

router = APIRouter()


@router.get("", response_model=SavedFilterListResponse)
def list_saved_filters(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> SavedFilterListResponse:
    return SavedFilterService(session).list_saved_filters(user)


@router.post("", response_model=SavedFilterResponse, status_code=status.HTTP_201_CREATED)
def create_saved_filter(
    payload: SavedFilterCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> SavedFilterResponse:
    return SavedFilterService(session).create_saved_filter(user, payload)


@router.get("/{saved_filter_id}", response_model=SavedFilterResponse)
def get_saved_filter(
    saved_filter_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> SavedFilterResponse:
    try:
        return SavedFilterService(session).get_saved_filter(user, saved_filter_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/{saved_filter_id}", response_model=SavedFilterResponse)
def update_saved_filter(
    saved_filter_id: int,
    payload: SavedFilterUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> SavedFilterResponse:
    try:
        return SavedFilterService(session).update_saved_filter(user, saved_filter_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/{saved_filter_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_filter(
    saved_filter_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> Response:
    try:
        SavedFilterService(session).delete_saved_filter(user, saved_filter_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)