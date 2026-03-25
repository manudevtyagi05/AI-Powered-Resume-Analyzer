from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.router import api_router
from .core.config import ensure_upload_dir, get_settings
from .core.logging import configure_logging


def _format_validation_field(location: tuple[Any, ...]) -> str:
    return ".".join(str(part) for part in location)


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    del request
    errors = [
        {
            "field": _format_validation_field(tuple(error.get("loc", ()))),
            "message": error.get("msg", "Invalid value."),
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Invalid request.",
            "errors": errors,
        },
    )


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.debug)
    ensure_upload_dir(settings)

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
    )
    application.state.settings = settings
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.frontend_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_exception_handler(RequestValidationError, validation_exception_handler)
    application.include_router(api_router, prefix=settings.api_prefix)
    return application


app = create_app()
