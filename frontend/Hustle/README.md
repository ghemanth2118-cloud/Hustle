# Hustle Frontend

Vite + React 19 + TypeScript + Tailwind CSS v4 frontend for Hustle.

## Setup

```bash
cd frontend/Hustle
npm install
```

## Run

```bash
npm run dev
```

Opens at `http://localhost:5173`.

## Environment Variables

Copy `.env.example` to `.env` if you want to override defaults (no API keys or secrets belong here):

- `VITE_API_URL` (default `http://localhost:8000`)
- `VITE_USE_MOCK` (default `true`)

## Switching Between Mock and Real API

- **Mock mode (default):** `VITE_USE_MOCK=true` (or omit `.env`). All endpoints in `src/lib/api.ts` return realistic stateful fixtures from `src/lib/mockData.ts`.
- **Real FastAPI backend:** Set `VITE_USE_MOCK=false` and `VITE_API_URL=http://localhost:8000` in `frontend/Hustle/.env`. Make sure the backend `.env` sets `FRONTEND_ORIGIN=http://localhost:5173`.

## Checks

```bash
npm run lint
npm run build
```
