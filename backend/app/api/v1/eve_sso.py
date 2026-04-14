from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.eve_sso import (
    EveSsoConnectResponse,
    EveSsoRefreshStatusResponse,
    LinkedCharacterListResponse,
)
from app.services.sso_service import SsoService

router = APIRouter()


@router.get("/connect-url", response_model=EveSsoConnectResponse)
def get_connect_url(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> EveSsoConnectResponse:
    try:
        return SsoService(session).get_connect_url(user)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/callback")
def callback(
    code: str = Query(...),
    state: str = Query(...),
    session: Session = Depends(get_db_session),
) -> RedirectResponse:
    try:
        redirect_url = SsoService(session).handle_callback(code, state)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return RedirectResponse(url=redirect_url, status_code=status.HTTP_302_FOUND)


@router.get("/characters", response_model=LinkedCharacterListResponse)
def list_characters(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> LinkedCharacterListResponse:
    return SsoService(session).list_linked_characters(user)


@router.delete("/characters/{linked_character_id}", status_code=status.HTTP_204_NO_CONTENT)
def unlink_character(
    linked_character_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> None:
    try:
        SsoService(session).unlink_character(user, linked_character_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/characters/{linked_character_id}/refresh-status", response_model=EveSsoRefreshStatusResponse)
def refresh_status(
    linked_character_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> EveSsoRefreshStatusResponse:
    try:
        return SsoService(session).get_refresh_status(user, linked_character_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc