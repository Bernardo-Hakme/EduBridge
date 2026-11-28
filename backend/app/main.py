"""FastAPI application factory and optional built-SPA serving."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.types import Scope

from app.content.loader import get_content
from app.db import create_db_and_tables
from app.routers import health, sessions, skills, students, teacher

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
        version="0.1.0",
        lifespan=lifespan,
    )
    application.include_router(health.router, prefix="/api")
    application.include_router(skills.router, prefix="/api")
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
