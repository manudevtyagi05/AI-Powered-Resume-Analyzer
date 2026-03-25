import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[4]
DOTENV_PATH = PROJECT_ROOT / ".env"


def _strip_optional_quotes(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def _load_dotenv(dotenv_path: Path = DOTENV_PATH) -> None:
    if not dotenv_path.exists():
        return

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = _strip_optional_quotes(value.strip())
        if key:
            os.environ.setdefault(key, value)


def _get_bool(name: str, default: bool) -> bool:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default

    try:
        return int(raw_value)
    except ValueError:
        return default


def _normalize_file_type(value: str) -> str:
    cleaned = value.strip().lower()
    if not cleaned:
        return ""
    if cleaned.startswith("."):
        return cleaned
    return f".{cleaned}"


def _get_allowed_file_types(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default

    normalized_values = tuple(
        file_type
        for file_type in (_normalize_file_type(item) for item in raw_value.split(","))
        if file_type
    )
    return normalized_values or default


def _get_string_list(name: str, default: tuple[str, ...] = ()) -> tuple[str, ...]:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default

    normalized_values = tuple(item.strip() for item in raw_value.split(",") if item.strip())
    return normalized_values or default


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    app_name: str
    app_version: str
    api_prefix: str
    debug: bool
    database_url: str
    upload_dir: Path
    max_file_size_bytes: int
    allowed_file_types: tuple[str, ...]
    frontend_origins: tuple[str, ...]

    @property
    def allowed_file_types_display(self) -> str:
        return ", ".join(self.allowed_file_types)

    @property
    def max_file_size_mb(self) -> float:
        return round(self.max_file_size_bytes / (1024 * 1024), 2)


@lru_cache
def get_settings() -> Settings:
    _load_dotenv()
    return Settings(
        app_name=os.getenv("APP_NAME", "AI-Powered Resume Analyzer API"),
        app_version=os.getenv("APP_VERSION", "0.1.0"),
        api_prefix=os.getenv("API_PREFIX", "/api/v1"),
        debug=_get_bool("DEBUG", False),
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5432/resume_analyzer",
        ),
        upload_dir=Path(os.getenv("UPLOAD_DIR", "uploads")).expanduser(),
        max_file_size_bytes=_get_int("MAX_FILE_SIZE_BYTES", 5 * 1024 * 1024),
        allowed_file_types=_get_allowed_file_types(
            "ALLOWED_FILE_TYPES",
            (".pdf", ".docx", ".txt"),
        ),
        frontend_origins=_get_string_list("FRONTEND_ORIGINS", ("http://localhost:5173",)),
    )


def ensure_upload_dir(settings: Settings | None = None) -> Path:
    active_settings = settings or get_settings()
    active_settings.upload_dir.mkdir(parents=True, exist_ok=True)
    return active_settings.upload_dir
