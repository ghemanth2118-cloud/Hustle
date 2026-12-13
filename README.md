# Hustle — Diagnostic AI Knowledge Map

Hustle maps study PDFs into an interactive prerequisite knowledge graph, runs adaptive diagnostic quizzes that trace wrong answers to missing foundational concepts, and schedules spaced revision.

## Prerequisites (Windows PowerShell)

- Python 3.11+ (tested on Python 3.13.7)
- Node.js 18+ and `npm`
- Optional: [Ollama](https://ollama.com/) with `qwen2.5:1.5b` pulled for live LLM concept/question extraction and RAG Q&A (uploads fall back to the pre-seeded Kinematics concepts when Ollama is unavailable)

## Setup

1. **Copy environment templates** (from the repository root):

   ```powershell
   Copy-Item .env.example .env
   Copy-Item frontend\Hustle\.env.example frontend\Hustle\.env
   ```

2. **Install backend dependencies**:

   ```powershell
   python -m pip install -r backend\requirements.txt
   ```

3. **Install frontend dependencies**:

   ```powershell
   cd frontend\Hustle
   npm install
   cd ..\..
   ```

## Environment Variables

### Backend (`.env`)
- `DATABASE_URL` — SQLite connection string (default `sqlite:///./hustle.db`)
- `FRONTEND_ORIGIN` — Allowed frontend origins (defaults to local development and `https://hustle-gamma.vercel.app`; CORS also allows `http://localhost:3000`)
- `OLLAMA_BASE_URL` — Local Ollama URL (default `http://localhost:11434`)
- `OLLAMA_MODEL` — Optional local model name (e.g. `qwen2.5:1.5b`); hosted providers are preferred when configured
- `RAG_EMBEDDING_MODEL`, `RAG_CHROMA_DIR`, `MIN_RELEVANCE_SCORE` — Local ChromaDB + ONNX embedding settings
- `GEMINI_API_KEY` + `GEMINI_MODEL`, `OPENROUTER_API_KEY` + `OPENROUTER_MODEL` — Optional hosted providers, tried in that order; keys stay backend-only and must never be exposed to the frontend

### Frontend (`frontend/Hustle/.env`)
- `VITE_USE_MOCK=false` — Uses the real FastAPI backend by default (set `true` for offline mock mode)
- `VITE_API_URL=http://localhost:8000` — Backend base URL

## Deployment

- **Render:** Create the backend from `render.yaml`. The blueprint uses Render's free service tier; SQLite and Chroma data are stored on ephemeral disk and can be lost when the service restarts or redeploys. Configure `GEMINI_API_KEY` / `GEMINI_MODEL` and optionally `OPENROUTER_API_KEY` / `OPENROUTER_MODEL` in Render's private environment settings. Gemini is tried first, then OpenRouter. Never put provider keys in frontend `VITE_` variables.
- **Vercel:** Set the project root to `frontend/Hustle`, build command to `npm run build`, and output directory to `dist`. Set `VITE_API_URL` to the Render service URL and `VITE_USE_MOCK=false`. Production builds fail if `VITE_API_URL` is missing instead of targeting a visitor's localhost.
- For a different Vercel production domain, set Render's `FRONTEND_ORIGIN` to that exact origin and redeploy the backend.

## Run Locally

Start the backend (Terminal 1):

```powershell
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Start the frontend (Terminal 2):

```powershell
cd frontend\Hustle
npm run dev
```

Open `http://localhost:5173` in your browser.

## Demo Flow

1. **Landing (`/`)**: Click **Try the demo** (or **Upload PDF** -> **Load demo chapter**).
2. **Processing (`/processing/1`)**: Polls `GET /documents/1/status` and redirects to the Knowledge Map once `ready`.
3. **Knowledge Map (`/map/1`)**: Inspect the 14 Kinematics concepts and prerequisite edges; select **Projectile Motion** and click **Practice this concept**.
4. **Quiz & Root-Cause Diagnosis (`/quiz/1`)**: Answer **Projectile Motion** wrong -> Hustle probes **Vector Components**, then **Vectors**, and displays the root-cause trace (`Vectors -> Vector Components -> Projectile Motion`).
5. **Gap Analysis (`/gaps/1`)**: Lists weak concepts with root-cause blockers and suggested actions.
6. **Revision Planner (`/revision`)**: Prioritizes **Vectors** first in **Today**; click **Mark reviewed** to move it to **Upcoming**.
7. **Dashboard (`/dashboard`)**: Shows the **Readiness estimate** (with tested coverage), status counts, streak, mastery trend, and chapters.

## Verification Commands

Backend tests (from repo root):

```powershell
python -m pytest tests -v
```

Frontend lint & build (from `frontend/Hustle`):

```powershell
npm run lint
npm run build
```

