from pathlib import Path

from ai_powered_resume_analyzer.app.core.config import ensure_upload_dir, get_settings


def test_settings_read_upload_configuration(monkeypatch) -> None:
    upload_dir = Path("tests/.tmp_uploads/incoming")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("MAX_FILE_SIZE_BYTES", "2048")
    monkeypatch.setenv("ALLOWED_FILE_TYPES", "pdf,.docx,txt")
    get_settings.cache_clear()

    try:
        settings = get_settings()
        created_dir = ensure_upload_dir(settings)
    finally:
        get_settings.cache_clear()

    assert settings.upload_dir == upload_dir
    assert settings.max_file_size_bytes == 2048
    assert settings.allowed_file_types == (".pdf", ".docx", ".txt")
    assert created_dir.exists()
