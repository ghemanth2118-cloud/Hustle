# RAG & LLM Setup Guide (Windows)

## 1. Prerequisites
- Python **3.11 or 3.12** (`3.12.10` verified)
- Windows 10/11 with PowerShell

## 2. Create Virtual Environment & Install Dependencies
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 3. Install Ollama & Pull a Local Model
```powershell
winget install --id Ollama.Ollama -e --accept-package-agreements --accept-source-agreements
```
Open a new terminal (or start Ollama) and verify:
```powershell
ollama --version
ollama pull qwen2.5:1.5b
ollama list
Invoke-RestMethod -Uri "http://localhost:11434/api/tags"
```

## 4. Configure Environment Variables
Copy `.env.example` to `.env` at the repo root (never commit `.env`):
```powershell
Copy-Item .env.example .env
```
Set at minimum:
```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:1.5b
RAG_EMBEDDING_MODEL=all-MiniLM-L6-v2
RAG_CHROMA_DIR=./chroma_db
MIN_RELEVANCE_SCORE=0.25
```

## 5. Run the Backend Server
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```
Verify:
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/ai/health"
```
