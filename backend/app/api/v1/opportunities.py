from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas.opportunity import (
    OpportunityHistoryResponse,
    OpportunityListResponse,
    OpportunityQueryParams,
    RecomputeOpportunitiesRequest,
    RecomputeOpportunitiesResponse,
)
from app.services.opportunity_service import OpportunityService

router = APIRouter()


@router.post(
    "/recompute", response_model=RecomputeOpportunitiesResponse, status_code=status.HTTP_200_OK
)
def recompute_opportunities(
    payload: RecomputeOpportunitiesRequest,
    session: Session = Depends(get_db_session),
) -> RecomputeOpportunitiesResponse:
    service = OpportunityService(session)
    try:
        return service.recompute_opportunities(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("", response_model=OpportunityListResponse)
def list_opportunities(
    snapshot_id: int | None = Query(default=None, ge=1),
    item_name: str | None = Query(default=None, max_length=255),
    source_station_name: str | None = Query(default=None, max_length=255),
    destination_station_name: str | None = Query(default=None, max_length=255),
    source_region_id: int | None = Query(default=None, ge=1),
    destination_region_id: int | None = Query(default=None, ge=1),
    min_estimated_profit: float | None = Query(default=None, ge=0),
    min_margin_percent: float | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_db_session),
) -> OpportunityListResponse:
    service = OpportunityService(session)
    params = OpportunityQueryParams(
        snapshot_id=snapshot_id,
        item_name=item_name,
        source_station_name=source_station_name,
        destination_station_name=destination_station_name,
        source_region_id=source_region_id,
        destination_region_id=destination_region_id,
        min_estimated_profit=min_estimated_profit,
        min_margin_percent=min_margin_percent,
        limit=limit,
        offset=offset,
    )
    response = service.list_opportunities(params)
    if response.total == 0 and snapshot_id is not None and response.snapshot_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No opportunities found for snapshot"
        )
    return response


@router.get("/history", response_model=OpportunityHistoryResponse)
def opportunity_history(
    item_type_id: int = Query(..., ge=1),
    source_region_id: int | None = Query(default=None, ge=1),
    destination_region_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    session: Session = Depends(get_db_session),
) -> OpportunityHistoryResponse:
    service = OpportunityService(session)
    try:
        return service.get_opportunity_history(
            item_type_id=item_type_id,
            source_region_id=source_region_id,
            destination_region_id=destination_region_id,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
