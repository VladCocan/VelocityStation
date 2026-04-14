from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.character import CharacterSyncRequest, CharacterSyncResponse, CharacterTradingContextSummary
from app.services.character_service import CharacterService

router = APIRouter()


@router.post("/sync/wallet", response_model=list[CharacterSyncResponse])
def sync_wallet(
    payload: CharacterSyncRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> list[CharacterSyncResponse]:
    try:
        return CharacterService(session).sync_wallet(user, payload.linked_character_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/sync/orders", response_model=list[CharacterSyncResponse])
def sync_orders(
    payload: CharacterSyncRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> list[CharacterSyncResponse]:
    try:
        return CharacterService(session).sync_orders(user, payload.linked_character_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/sync/assets", response_model=list[CharacterSyncResponse])
def sync_assets(
    payload: CharacterSyncRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> list[CharacterSyncResponse]:
    try:
        return CharacterService(session).sync_assets(user, payload.linked_character_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/context", response_model=CharacterTradingContextSummary)
def get_context(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> CharacterTradingContextSummary:
    try:
        return CharacterService(session).get_trading_context(user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc