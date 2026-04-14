from app.config.settings import get_settings
from app.repositories.system_repository import SystemRepository
from app.schemas.system import ServiceTarget, SystemInfoResponse


class SystemService:
    def __init__(self, repository: SystemRepository | None = None) -> None:
        self.settings = get_settings()
        self.repository = repository or SystemRepository(self.settings)

    def get_system_info(self) -> SystemInfoResponse:
        runtime = self.repository.get_runtime_snapshot()

        return SystemInfoResponse(
            app_name=self.settings.app_name,
            environment=self.settings.app_env,
            version=self.settings.app_version,
            api_prefix=self.settings.api_v1_prefix,
            python_version=str(runtime["python_version"]),
            database=ServiceTarget(**self.repository.get_database_target()),
            redis=ServiceTarget(**self.repository.get_redis_target()),
        )
