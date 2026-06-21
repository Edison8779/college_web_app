from pydantic import BaseModel


class ServiceStatus(BaseModel):
    status: str  # ok | error | skipped
    detail: str | None = None


class HealthResponse(BaseModel):
    status: str
    database: ServiceStatus
    redis: ServiceStatus
    s3: ServiceStatus
    google_oauth: ServiceStatus
    apple_oauth: ServiceStatus
    firebase: ServiceStatus
