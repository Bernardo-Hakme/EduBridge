"""FastAPI application factory and optional built-SPA serving."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.types import Scope

from app.content.loader import get_content
from app.db import create_db_and_tables
from app.errors import ApiError
from app.routers import cohorts, health, sessions, skills, students, teacher

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class SPAStaticFiles(StaticFiles):
    """Serve built assets and route missing browser paths to the SPA entrypoint."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        """Return a static file or the frontend entrypoint for an unknown route.

        Args:
            path: Relative request path handled by the mount.
            scope: ASGI request scope passed through to Starlette.

        Returns:
            Response: The requested file or the single-page app entrypoint.

        Raises:
            HTTPException: For non-404 errors or if the SPA entrypoint is missing.
        """
        try:
            return await super().get_response(path, scope)
        except HTTPException as error:
            if error.status_code != 404 or path == "api" or path.startswith("api/"):
                raise
            return await super().get_response("index.html", scope)


def error_response(
    status_code: int,
    code: str,
    message: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Return the one error shape: ``{"error": {"code", "message"}}``."""
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
        headers=headers,
    )


def install_error_handlers(application: FastAPI) -> None:
    """Render every error, including framework ones, in the shared shape."""

    @application.exception_handler(ApiError)
    async def _api_error(_: Request, error: ApiError) -> JSONResponse:
        return error_response(
            error.status_code, error.code, error.message, error.headers
        )

    @application.exception_handler(HTTPException)
    async def _http_error(_: Request, error: HTTPException) -> JSONResponse:
        code = {404: "not_found", 405: "method_not_allowed"}.get(
            error.status_code, f"http_{error.status_code}"
        )
        return error_response(error.status_code, code, str(error.detail))

    @application.exception_handler(RequestValidationError)
    async def _validation_error(
        _: Request, error: RequestValidationError
    ) -> JSONResponse:
        details = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in error.errors()
        )
        return error_response(422, "validation_error", details)

    @application.exception_handler(Exception)
    async def _unexpected(_: Request, error: Exception) -> JSONResponse:
        del error
        return error_response(500, "internal_error", "Internal server error")


def create_app() -> FastAPI:
    """Create the API, route table, startup hook, and optional SPA handler.

    Returns:
        FastAPI: Configured EduBridge application.
    """

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        """Validate content (fails loudly) and create missing tables."""
        get_content()
        create_db_and_tables()
        yield

    application = FastAPI(
        title="EduBridge API",
        version="0.2.0",
        lifespan=lifespan,
    )
    install_error_handlers(application)
    application.include_router(health.router, prefix="/api")
    application.include_router(skills.router, prefix="/api")
    application.include_router(cohorts.router, prefix="/api")
    application.include_router(sessions.router, prefix="/api")
    application.include_router(students.router, prefix="/api")
    application.include_router(teacher.router, prefix="/api")

    if FRONTEND_DIST.is_dir():
        application.mount(
            "/",
            SPAStaticFiles(directory=FRONTEND_DIST, html=True),
            name="frontend",
        )

    else:

        @application.get("/", include_in_schema=False)
        def api_root() -> dict[str, str]:
            """Explain that the frontend development server runs separately."""
            return {"message": "EduBridge API is running; start Vite on port 5173."}

    return application


app = create_app()
