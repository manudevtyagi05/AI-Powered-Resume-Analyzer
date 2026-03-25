from collections.abc import Generator
from dataclasses import dataclass
import os
from pathlib import Path
from shutil import rmtree
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from ai_powered_resume_analyzer.app import models  # noqa: F401
from ai_powered_resume_analyzer.app.core.config import get_settings
from ai_powered_resume_analyzer.app.core.database import Base, get_db_session, reset_database_state
from ai_powered_resume_analyzer.app.main import create_app


POSTGRES_TEST_DATABASE_ENV_VARS = (
    "TEST_DATABASE_URL",
    "POSTGRES_TEST_DATABASE_URL",
)


@dataclass
class TestRuntime:
    """Per-test app runtime with isolated database and upload storage."""

    app: FastAPI
    session_factory: sessionmaker[Session]
    upload_dir: Path
    engine: Engine



def _create_testing_engine(database_url: str) -> Engine:
    connect_args: dict[str, object] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    return create_engine(
        database_url,
        connect_args=connect_args,
        pool_pre_ping=not database_url.startswith("sqlite"),
    )



def _build_test_runtime(database_url: str, upload_dir: Path) -> TestRuntime:
    application = create_app()
    engine = _create_testing_engine(database_url)

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    testing_session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        class_=Session,
    )
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    def override_db_session() -> Generator[Session, None, None]:
        session = testing_session_factory()
        try:
            yield session
        finally:
            session.close()

    application.dependency_overrides[get_db_session] = override_db_session

    return TestRuntime(
        app=application,
        session_factory=testing_session_factory,
        upload_dir=upload_dir,
        engine=engine,
    )



def _cleanup_test_runtime(runtime: TestRuntime) -> None:
    runtime.app.dependency_overrides.clear()
    Base.metadata.drop_all(runtime.engine)
    runtime.engine.dispose()



def _resolve_postgres_test_database_url() -> str | None:
    for env_var in POSTGRES_TEST_DATABASE_ENV_VARS:
        value = os.getenv(env_var)
        if value:
            return value
    return None


@pytest.fixture
def test_runtime(monkeypatch: pytest.MonkeyPatch) -> Generator[TestRuntime, None, None]:
    runtime_root = Path("tests/.runtime") / uuid4().hex
    upload_dir = (runtime_root / "uploads").resolve()
    database_path = (runtime_root / "test.db").resolve()
    runtime_root.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("API_PREFIX", "/api/v1")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path.as_posix()}")
    get_settings.cache_clear()
    reset_database_state()

    runtime = _build_test_runtime(
        database_url=f"sqlite:///{database_path.as_posix()}",
        upload_dir=upload_dir,
    )

    try:
        yield runtime
    finally:
        _cleanup_test_runtime(runtime)
        if runtime_root.exists():
            rmtree(runtime_root, ignore_errors=True)
        get_settings.cache_clear()
        reset_database_state()


@pytest.fixture
def client(test_runtime: TestRuntime) -> Generator[TestClient, None, None]:
    with TestClient(test_runtime.app) as test_client:
        yield test_client


@pytest.fixture
def db_session(test_runtime: TestRuntime) -> Generator[Session, None, None]:
    session = test_runtime.session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def upload_dir(test_runtime: TestRuntime) -> Path:
    return test_runtime.upload_dir


@pytest.fixture
def postgres_test_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestRuntime, None, None]:
    database_url = _resolve_postgres_test_database_url()
    if database_url is None:
        pytest.skip(
            "Set TEST_DATABASE_URL or POSTGRES_TEST_DATABASE_URL to run PostgreSQL integration tests."
        )
    if not database_url.startswith("postgresql"):
        pytest.fail(
            "PostgreSQL integration tests require a postgresql:// or postgresql+psycopg:// URL."
        )

    runtime_root = Path("tests/.runtime") / f"postgres_{uuid4().hex}"
    upload_dir = (runtime_root / "uploads").resolve()
    runtime_root.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("API_PREFIX", "/api/v1")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()
    reset_database_state()

    try:
        runtime = _build_test_runtime(database_url=database_url, upload_dir=upload_dir)
    except OperationalError as exc:
        if runtime_root.exists():
            rmtree(runtime_root, ignore_errors=True)
        get_settings.cache_clear()
        reset_database_state()
        pytest.fail(
            "Could not connect to the PostgreSQL test database. "
            "Check TEST_DATABASE_URL or POSTGRES_TEST_DATABASE_URL. "
            f"Original error: {exc}"
        )

    try:
        yield runtime
    finally:
        _cleanup_test_runtime(runtime)
        if runtime_root.exists():
            rmtree(runtime_root, ignore_errors=True)
        get_settings.cache_clear()
        reset_database_state()


@pytest.fixture
def postgres_client(postgres_test_runtime: TestRuntime) -> Generator[TestClient, None, None]:
    with TestClient(postgres_test_runtime.app) as test_client:
        yield test_client


@pytest.fixture
def postgres_db_session(postgres_test_runtime: TestRuntime) -> Generator[Session, None, None]:
    session = postgres_test_runtime.session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def postgres_upload_dir(postgres_test_runtime: TestRuntime) -> Path:
    return postgres_test_runtime.upload_dir
