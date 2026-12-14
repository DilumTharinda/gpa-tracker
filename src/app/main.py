"""FastAPI application wiring and global structured error handlers."""

from __future__ import annotations

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api import courses, eligibility, gpa, planner, results, settings, turnstile
from app.auth import get_current_user_email
from app.config import AppError
from app.schemas import MeResponse


def create_app() -> FastAPI:
    application = FastAPI(title="GPA Tracker API", version="1.0.0")

    @application.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
        return response

    @application.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {}
        loc = ".".join(str(p) for p in first.get("loc", []))
        msg = first.get("msg", "Invalid request payload.")
        detail = f"{loc}: {msg}" if loc else msg
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "validation_error", "message": detail}},
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        print(f"[ERROR] {request.method} {request.url.path}: {type(exc).__name__}: {exc}")
        env = request.scope.get("env")
        env_name = str(getattr(env, "ENVIRONMENT", "development") if env is not None else "development").lower()
        msg = (
            f"{type(exc).__name__}: {exc}"
            if env_name != "production"
            else "Internal server error."
        )
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "internal_error", "message": msg}},
        )

    @application.get("/api/me", response_model=MeResponse, tags=["auth"])
    async def get_me(email: str = Depends(get_current_user_email)) -> MeResponse:
        return MeResponse(email=email)

    application.include_router(settings.router)
    application.include_router(courses.router)
    application.include_router(results.router)
    application.include_router(gpa.router)
    application.include_router(planner.router)
    application.include_router(eligibility.router)
    application.include_router(turnstile.router)

    return application


app = create_app()
