from fastapi.testclient import TestClient

from ai_powered_resume_analyzer.app.core.config import get_settings
from ai_powered_resume_analyzer.app.main import create_app


def test_settings_read_frontend_origins(monkeypatch) -> None:
    monkeypatch.setenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173, https://resume-analyzer.example.com",
    )
    get_settings.cache_clear()

    try:
        settings = get_settings()
    finally:
        get_settings.cache_clear()

    assert settings.frontend_origins == (
        "http://localhost:5173",
        "https://resume-analyzer.example.com",
    )


def test_health_endpoint_includes_cors_headers_for_allowed_frontend(monkeypatch) -> None:
    monkeypatch.setenv("FRONTEND_ORIGINS", "http://localhost:5173")
    get_settings.cache_clear()

    try:
        app = create_app()
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/health",
                headers={"Origin": "http://localhost:5173"},
            )
    finally:
        get_settings.cache_clear()

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.headers["access-control-allow-credentials"] == "true"
