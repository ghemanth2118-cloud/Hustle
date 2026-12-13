# Hustle Backend

FastAPI backend for Hustle (Python 3.11+).

## Setup

1. Create and activate a Python 3.11+ virtual environment inside `/backend`:

   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install pinned dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

## Environment Variables

Copy `/.env.example` to `.env` and set values locally (never commit `.env`):

- `GEMINI_API_KEY`
- `GEMINI_MODEL`
- `OPENROUTER_API_KEY`
- `OPENROUTER_MODEL`
- `DATABASE_URL`
- `FRONTEND_ORIGIN`

The server starts even if optional environment variables are unset (warnings log variable names only).

## Run

From `/backend`:

```powershell
uvicorn main:app --reload
```

Verify `GET http://127.0.0.1:8000/health` returns `{"status": "ok"}`.

## Test

From the repository root:

```powershell
pytest tests/api
```
