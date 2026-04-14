from fastapi import APIRouter

from app.schemas.system import SystemInfoResponse
from app.services.system_service import SystemService

router = APIRouter()


@router.get("/info", response_model=SystemInfoResponse)
def system_info() -> SystemInfoResponse:
    return SystemService().get_system_info()
