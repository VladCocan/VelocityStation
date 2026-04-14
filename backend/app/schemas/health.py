from pydantic import BaseModel


class DependencyStatus(BaseModel):
    name: str
    status: str


class HealthResponse(BaseModel):
    status: str
    service: str
    environment: str
    dependencies: list[DependencyStatus]
