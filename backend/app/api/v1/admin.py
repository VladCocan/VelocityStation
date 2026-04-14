from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_admin_user
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.admin import (
    AdminDashboardOverviewResponse,
    EsiConfigCheckResponse,
    EsiStatusResponse,
    LiveIngestRequest,
    LiveIngestResponse,
)
from app.services.admin_service import AdminService
from app.services.esi_admin_service import EsiAdminService
from app.services.providers.exceptions import (
    ProviderConfigurationError,
    ProviderHttpError,
    ProviderUnavailableError,
)

router = APIRouter()


@router.get("/overview", response_model=AdminDashboardOverviewResponse)
def admin_overview(
    _: User = Depends(get_admin_user),
    session: Session = Depends(get_db_session),
) -> AdminDashboardOverviewResponse:
    return AdminService(session).get_overview()


@router.get("/esi/config-check", response_model=EsiConfigCheckResponse)
def esi_config_check(
    _: User = Depends(get_admin_user),
    session: Session = Depends(get_db_session),
) -> EsiConfigCheckResponse:
    service = EsiAdminService(session)
    return service.get_config_check()


@router.get("/esi/status", response_model=EsiStatusResponse)
def esi_status(
    _: User = Depends(get_admin_user),
    session: Session = Depends(get_db_session),
) -> EsiStatusResponse:
    service = EsiAdminService(session)
    return service.get_status()


@router.post("/ingest/live", response_model=LiveIngestResponse, status_code=status.HTTP_201_CREATED)
def ingest_live_market(
    payload: LiveIngestRequest,
    _: User = Depends(get_admin_user),
    session: Session = Depends(get_db_session),
) -> LiveIngestResponse:
    service = EsiAdminService(session)
    try:
        return service.ingest_live_market(payload)
    except ProviderConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ProviderUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ProviderHttpError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc