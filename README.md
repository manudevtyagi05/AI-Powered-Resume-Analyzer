# AI-Powered Resume Analyzer

The repository is organized into two top-level apps:

- `backend/`: FastAPI API, Python package, Alembic migrations, environment files, and Python tests
- `frontend/`: Vite + React + TypeScript dashboard

## Repo structure

- `backend/pyproject.toml`: backend project configuration
- `backend/src/ai_powered_resume_analyzer/`: backend application package
- `backend/alembic/`: backend database migrations
- `backend/tests/`: backend test suite
- `frontend/`: frontend application

## Backend commands

```powershell
cd backend
uv run ai-powered-resume-analyzer
uv add <package-name>
uv lock
uv sync
```

## Frontend commands

```powershell
cd frontend
npm install
npm test
npm run build
npm run dev
```

## Local development

Run the API and frontend in separate terminals.

Backend:

```powershell
cd backend
$env:UV_CACHE_DIR='.uv-cache'
uv run uvicorn ai_powered_resume_analyzer.app.main:app --reload
```

Frontend:

```powershell
cd frontend
npm run dev
```

The backend defaults to `FRONTEND_ORIGINS=http://localhost:5173`, and the frontend dev server proxies `/api` requests to `http://127.0.0.1:8000` by default.

## Environment notes

- `backend/.env` / `backend/.env.example`: set `DATABASE_URL`, `UPLOAD_DIR`, and `FRONTEND_ORIGINS`
- `frontend/.env.example`: set `VITE_API_BASE_URL` for deployed environments, or leave it empty in local development and use the Vite `/api` proxy

## Running tests

Backend unit and API tests:

```powershell
cd backend
$env:UV_CACHE_DIR='.uv-cache'
uv run pytest
```

PostgreSQL integration tests:

```powershell
cd backend
$env:UV_CACHE_DIR='.uv-cache'
$env:TEST_DATABASE_URL='postgresql+psycopg://user:password@localhost:5432/resume_analyzer_test'
uv run pytest -m integration
```

Use a dedicated test database because the fixture resets the schema with `drop_all()` and `create_all()` before each integration test.

## Deployment notes

- Deploy `frontend/` to Vercel or Netlify
- Deploy the FastAPI backend from `backend/` separately
- Production requires matching frontend origins in `FRONTEND_ORIGINS` and the deployed API URL in `VITE_API_BASE_URL`
