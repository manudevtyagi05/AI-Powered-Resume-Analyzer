from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response payload for the health check endpoint."""

    status: str
    app_name: str
    version: str
