from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.watchlist import (
    WatchlistCreate,
    WatchlistItemCreate,
    WatchlistItemResponse,
    WatchlistListResponse,
    WatchlistResponse,
    WatchlistUpdate,
)
from app.services.watchlist_service import WatchlistService

router = APIRouter()


@router.get("", response_model=WatchlistListResponse)
def list_watchlists(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> WatchlistListResponse:
    return WatchlistService(session).list_watchlists(user)


@router.post("", response_model=WatchlistResponse, status_code=status.HTTP_201_CREATED)
def create_watchlist(
    payload: WatchlistCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> WatchlistResponse:
    return WatchlistService(session).create_watchlist(user, payload)


@router.get("/{watchlist_id}", response_model=WatchlistResponse)
def get_watchlist(
    watchlist_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> WatchlistResponse:
    try:
        return WatchlistService(session).get_watchlist(user, watchlist_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/{watchlist_id}", response_model=WatchlistResponse)
def update_watchlist(
    watchlist_id: int,
    payload: WatchlistUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> WatchlistResponse:
    try:
        return WatchlistService(session).update_watchlist(user, watchlist_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/{watchlist_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_watchlist(
    watchlist_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> Response:
    try:
        WatchlistService(session).delete_watchlist(user, watchlist_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{watchlist_id}/items",
    response_model=WatchlistItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_watchlist_item(
    watchlist_id: int,
    payload: WatchlistItemCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> WatchlistItemResponse:
    try:
        return WatchlistService(session).add_watchlist_item(user, watchlist_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/{watchlist_id}/items/{watchlist_item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_watchlist_item(
    watchlist_id: int,
    watchlist_item_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> Response:
    try:
        WatchlistService(session).delete_watchlist_item(user, watchlist_id, watchlist_item_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)