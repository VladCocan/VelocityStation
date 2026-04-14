from pydantic import BaseModel


class ServiceTarget(BaseModel):
    scheme: str | None
    host: str | None
    port: int | None
    database: str | int | None


class SystemInfoResponse(BaseModel):
    app_name: str
    environment: str
    version: str
    api_prefix: str
    python_version: str
    database: ServiceTarget
    redis: ServiceTarget
