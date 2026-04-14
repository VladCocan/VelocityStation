from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse

from app.api.router import api_router
from app.config.settings import get_settings
from app.core.logging import configure_logging, get_logger
from app.schemas.health import HealthResponse
from app.services.health_service import HealthService

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging(settings.log_level)
    logger = get_logger(__name__)
    logger.info("backend.startup", extra={"app_env": settings.app_env})
    yield
    logger.info("backend.shutdown")


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.parsed_cors_allowed_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def log_request(request: Request, call_next):
        logger = get_logger("app.request")
        started_at = perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((perf_counter() - started_at) * 1000, 2)
            logger.exception(
                "request.failed",
                extra={
                    "path": request.url.path,
                    "method": request.method,
                    "status_code": 500,
                    "duration_ms": duration_ms,
                },
            )
            raise

        duration_ms = round((perf_counter() - started_at) * 1000, 2)
        logger.info(
            "request.completed",
            extra={
                "path": request.url.path,
                "method": request.method,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger = get_logger("app.exception")
        logger.exception(
            "request.unhandled_exception",
            extra={
                "path": request.url.path,
                "method": request.method,
                "status_code": 500,
            },
        )
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    application.include_router(api_router)

    @application.get("/health", response_model=HealthResponse, tags=["health"])
    def root_healthcheck() -> HealthResponse:
        return HealthService().get_health()

    @application.get("/ready", response_model=HealthResponse, tags=["health"])
    def readiness_check() -> HealthResponse:
        return HealthService().get_health()

    @application.get("/metrics", response_class=PlainTextResponse, tags=["metrics"])
    def metrics() -> PlainTextResponse:
        if not settings.metrics_enabled:
            return PlainTextResponse("metrics_disabled 1\n", status_code=404)
        body = "\n".join(
            [
                "# HELP velocitystation_backend_info Static backend build information",
                "# TYPE velocitystation_backend_info gauge",
                f'velocitystation_backend_info{{version="{settings.app_version}",environment="{settings.app_env}"}} 1',
            ]
        )
        return PlainTextResponse(f"{body}\n")

    return application


app = create_app()
