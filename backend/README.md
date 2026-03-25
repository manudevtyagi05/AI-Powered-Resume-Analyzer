# AI-Powered Resume Analyzer Backend

This directory contains the FastAPI backend, Python package, Alembic migrations, environment files, and Python tests for the project.

## Layout

- `src/ai_powered_resume_analyzer/`: application package
- `alembic/`: database migrations
- `tests/`: backend test suite
- `.env` / `.env.example`: local backend environment configuration

## Useful commands

```powershell
uv run ai-powered-resume-analyzer
uv run uvicorn ai_powered_resume_analyzer.app.main:app --reload
uv run pytest
uv run pytest -m integration
```
