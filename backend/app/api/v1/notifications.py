from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.notification import (
    NotificationChannelCreate,
    NotificationChannelListResponse,
    NotificationChannelResponse,
    NotificationChannelUpdate,
    NotificationDeliveryListResponse,
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
    NotificationProcessResponse,
)
from app.services.notification_service import NotificationService

router = APIRouter()


@router.get("/preferences", response_model=NotificationPreferenceResponse)
def get_preferences(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> NotificationPreferenceResponse:
    return NotificationService(session).get_preferences(user)


@router.patch("/preferences", response_model=NotificationPreferenceResponse)
def update_preferences(
    payload: NotificationPreferenceUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> NotificationPreferenceResponse:
    return NotificationService(session).update_preferences(user, payload)


@router.get("/channels", response_model=NotificationChannelListResponse)
def list_channels(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> NotificationChannelListResponse:
    return NotificationService(session).list_channels(user)


@router.post("/channels", response_model=NotificationChannelResponse, status_code=status.HTTP_201_CREATED)
def create_channel(
    payload: NotificationChannelCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> NotificationChannelResponse:
    return NotificationService(session).create_channel(user, payload)


@router.patch("/channels/{channel_id}", response_model=NotificationChannelResponse)
def update_channel(
    channel_id: int,
    payload: NotificationChannelUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> NotificationChannelResponse:
    try:
        return NotificationService(session).update_channel(user, channel_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/channels/{channel_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_channel(
    channel_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> Response:
    try:
        NotificationService(session).delete_channel(user, channel_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/deliveries", response_model=NotificationDeliveryListResponse)
def list_deliveries(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> NotificationDeliveryListResponse:
    return NotificationService(session).list_deliveries(user)


@router.post("/process", response_model=NotificationProcessResponse)
def process_notifications(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> NotificationProcessResponse:
    service = NotificationService(session)
    service.queue_alert_notifications_for_user(user)
    return service.process_pending_deliveries(user)