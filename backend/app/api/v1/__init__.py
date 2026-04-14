from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.alerts import router as alerts_router
from app.api.v1.auth import router as auth_router
from app.api.v1.billing import router as billing_router
from app.api.v1.characters import router as characters_router
from app.api.v1.eve_sso import router as eve_sso_router
from app.api.v1.health import router as health_router
from app.api.v1.market import router as market_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.opportunities import router as opportunities_router
from app.api.v1.saved_filters import router as saved_filters_router
from app.api.v1.system import router as system_router
from app.api.v1.watchlists import router as watchlists_router

router = APIRouter()
router.include_router(admin_router, prefix="/admin", tags=["admin"])
router.include_router(alerts_router, prefix="/alerts", tags=["alerts"])
router.include_router(auth_router, prefix="/auth", tags=["auth"])
router.include_router(billing_router, prefix="/billing", tags=["billing"])
router.include_router(characters_router, prefix="/characters", tags=["characters"])
router.include_router(eve_sso_router, prefix="/eve-sso", tags=["eve-sso"])
router.include_router(health_router, tags=["health"])
router.include_router(market_router, prefix="/market", tags=["market"])
router.include_router(notifications_router, prefix="/notifications", tags=["notifications"])
router.include_router(opportunities_router, prefix="/opportunities", tags=["opportunities"])
router.include_router(saved_filters_router, prefix="/saved-filters", tags=["saved-filters"])
router.include_router(system_router, prefix="/system", tags=["system"])
router.include_router(watchlists_router, prefix="/watchlists", tags=["watchlists"])
