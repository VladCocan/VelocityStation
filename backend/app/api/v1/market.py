from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas.market import (
    IngestMarketRequest,
    IngestMarketResponse,
    ItemListResponse,
    LatestSnapshotResponse,
    RegionListResponse,
)
from app.services.ingestion_service import IngestionService
from app.services.providers.exceptions import (
    ProviderConfigurationError,
    ProviderHttpError,
    ProviderNotReadyError,
    ProviderUnavailableError,
)

router = APIRouter()


@router.post("/ingest", response_model=IngestMarketResponse, status_code=status.HTTP_201_CREATED)
def ingest_market_data(
    payload: IngestMarketRequest,
    session: Session = Depends(get_db_session),
) -> IngestMarketResponse:
    service = IngestionService(session)
    try:
        return service.ingest_market_data(payload)
    except ProviderNotReadyError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc)) from exc
    except ProviderConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ProviderUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ProviderHttpError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/snapshots/latest", response_model=LatestSnapshotResponse)
def latest_snapshot(session: Session = Depends(get_db_session)) -> LatestSnapshotResponse:
    service = IngestionService(session)
    snapshot = service.get_latest_snapshot()

    if snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No market snapshots available"
        )

    return snapshot


@router.get("/regions", response_model=RegionListResponse)
def list_regions(
    search: str | None = Query(default=None, max_length=255),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_db_session),
) -> RegionListResponse:
    service = IngestionService(session)
    return service.list_regions(search=search, limit=limit)


@router.get("/items", response_model=ItemListResponse)
def list_items(
    search: str | None = Query(default=None, max_length=255),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_db_session),
) -> ItemListResponse:
    service = IngestionService(session)
    return service.list_item_types(search=search, limit=limit)
