from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.billing import (
    BillingOverviewResponse,
    BillingWebhookRequest,
    BillingWebhookResponse,
    CheckoutSessionRequest,
    CheckoutSessionResponse,
)
from app.services.billing_service import BillingService

router = APIRouter()


@router.get("/overview", response_model=BillingOverviewResponse)
def get_billing_overview(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> BillingOverviewResponse:
    return BillingService(session).get_overview(user)


@router.post("/checkout", response_model=CheckoutSessionResponse)
def create_checkout_session(
    payload: CheckoutSessionRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> CheckoutSessionResponse:
    try:
        return BillingService(session).create_checkout_session(user, payload.plan_code)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/webhook", response_model=BillingWebhookResponse)
def billing_webhook(
    payload: BillingWebhookRequest,
    session: Session = Depends(get_db_session),
) -> BillingWebhookResponse:
    return BillingService(session).handle_webhook(payload)