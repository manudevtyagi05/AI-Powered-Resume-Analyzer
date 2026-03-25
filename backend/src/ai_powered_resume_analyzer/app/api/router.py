from fastapi import APIRouter

from .routes import analyses, health, resumes

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(resumes.router, prefix="/resumes", tags=["resumes"])
api_router.include_router(analyses.router, prefix="/analyses", tags=["analyses"])
