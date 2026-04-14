from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.alerts import (
    AlertReadResponse,
    AlertReadUpdate,
    AlertRuleCreate,
    AlertRuleListResponse,
    AlertRuleResponse,
    AlertRuleUpdate,
    EvaluateAlertsRequest,
    EvaluateAlertsResponse,
    GeneratedAlertListResponse,
    MarkAllAlertsReadRequest,
    MarkAllAlertsReadResponse,
)
from app.services.alert_service import AlertService

router = APIRouter()


@router.get("/rules", response_model=AlertRuleListResponse)
def list_alert_rules(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> AlertRuleListResponse:
    return AlertService(session).list_rules(user)


@router.post("/rules", response_model=AlertRuleResponse, status_code=status.HTTP_201_CREATED)
def create_alert_rule(
    payload: AlertRuleCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> AlertRuleResponse:
    return AlertService(session).create_rule(user, payload)


@router.get("/rules/{rule_id}", response_model=AlertRuleResponse)
def get_alert_rule(
    rule_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> AlertRuleResponse:
    try:
        return AlertService(session).get_rule(user, rule_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/rules/{rule_id}", response_model=AlertRuleResponse)
def update_alert_rule(
    rule_id: int,
    payload: AlertRuleUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> AlertRuleResponse:
    try:
        return AlertService(session).update_rule(user, rule_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_alert_rule(
    rule_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> Response:
    try:
        AlertService(session).delete_rule(user, rule_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/evaluate", response_model=EvaluateAlertsResponse)
def evaluate_alerts(
    payload: EvaluateAlertsRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> EvaluateAlertsResponse:
    try:
        return AlertService(session).evaluate_alerts(user, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("", response_model=GeneratedAlertListResponse)
def list_alerts(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> GeneratedAlertListResponse:
    return AlertService(session).list_alerts(user, unread_only=unread_only, limit=limit, offset=offset)


@router.patch("/{alert_id}/read", response_model=AlertReadResponse)
def mark_alert_read(
    alert_id: int,
    payload: AlertReadUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> AlertReadResponse:
    try:
        return AlertService(session).mark_alert_read(user, alert_id, payload.is_read)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/read-all", response_model=MarkAllAlertsReadResponse)
def mark_all_alerts_read(
    payload: MarkAllAlertsReadRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db_session),
) -> MarkAllAlertsReadResponse:
    return AlertService(session).mark_all_read(user, payload.scope_type)