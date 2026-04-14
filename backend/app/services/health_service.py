from app.config.settings import get_settings
from app.repositories.system_repository import SystemRepository
from app.schemas.health import DependencyStatus, HealthResponse


class HealthService:
    def __init__(self, repository: SystemRepository | None = None) -> None:
        self.settings = get_settings()
        self.repository = repository or SystemRepository(self.settings)

    def get_health(self) -> HealthResponse:
        dependencies = [
            DependencyStatus(
                name="database",
                status="ok" if self.repository.check_database() else "unreachable",
            ),
            DependencyStatus(
                name="redis",
                status="ok" if self.repository.check_redis() else "unreachable",
            ),
        ]
        overall_status = "ok" if all(item.status == "ok" for item in dependencies) else "degraded"

        return HealthResponse(
            status=overall_status,
            service="backend",
            environment=self.settings.app_env,
            dependencies=dependencies,
        )
