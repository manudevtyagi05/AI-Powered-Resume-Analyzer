from .analyses import router as analyses_router
from .health import router as health_router
from .resumes import router as resumes_router

__all__ = ["analyses_router", "health_router", "resumes_router"]
