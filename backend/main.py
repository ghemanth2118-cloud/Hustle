"""FastAPI entrypoint for the Hustle backend."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

try:
    from backend.config import settings
    from backend.db import init_db
    from backend.routes_documents import router as documents_router
    from backend.routes_progress import router as progress_router
    from backend.routes_quiz import router as quiz_router
    from backend.routes_rag_ai import router as rag_ai_router
except ImportError:
    from config import settings
    from db import init_db
    from routes_documents import router as documents_router
    from routes_progress import router as progress_router
    from routes_quiz import router as quiz_router
    from routes_rag_ai import router as rag_ai_router

logger = logging.getLogger("hustle.api")

_HTTP_STATUS_CODES: dict[int, str] = {
    400: "BAD_REQUEST",
    404: "NOT_FOUND",
    409: "NOT_READY",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    500: "INTERNAL_ERROR",
}


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    """Build a JSON response matching the doc 05 error contract."""
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
    )


@asynccontextmanager
async def _lifespan(_application: FastAPI) -> AsyncIterator[None]:
    """Initialize database tables and default demo student on startup."""
    init_db()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    application = FastAPI(title="Hustle API", lifespan=_lifespan)

    configured_origins = [
        o.strip().rstrip("/")
        for o in settings.FRONTEND_ORIGIN.split(",")
        if o.strip()
    ]
    allowed_origins = list(
        dict.fromkeys(
            origin
            for origin in (
                *configured_origins,
                "https://hustle-khaki-sigma.vercel.app",
                "http://localhost:5173",
                "http://localhost:3000",
                "http://127.0.0.1:5173",
                "http://127.0.0.1:3000",
            )
            if origin
        )
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        if isinstance(exc.detail, dict) and "code" in exc.detail and "message" in exc.detail:
            code = str(exc.detail["code"])
            message = str(exc.detail["message"])
        else:
            code = _HTTP_STATUS_CODES.get(exc.status_code, f"HTTP_{exc.status_code}")
            message = str(exc.detail) if exc.detail else "Request failed."
        return _error_response(exc.status_code, code, message)

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        parts = [
            f"{'.'.join(str(loc) for loc in err.get('loc', ()))}: {err.get('msg', 'invalid')}"
            for err in exc.errors()
        ]
        message = "; ".join(parts) if parts else "Request validation failed."
        return _error_response(422, "VALIDATION_ERROR", message)

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled exception during %s %s", request.method, request.url.path)
        return _error_response(500, "INTERNAL_ERROR", "An internal error occurred.")

    @application.get("/health")
    async def health() -> dict[str, str]:
        """Return service health status."""
        return {"status": "ok"}

    application.include_router(rag_ai_router)
    application.include_router(documents_router)
    application.include_router(quiz_router)
    application.include_router(progress_router)

    return application


app = create_app()
