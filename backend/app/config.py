"""Application settings loaded from environment variables and a local .env file."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Runtime configuration.

    Args:
        database_url: Database URL (``sqlite:///relative/or//absolute/path``).
        llm_enabled: Whether optional teacher-explanation integration is requested.
        llm_api_key: Optional provider key; it is never required for app startup.
        llm_model: Claude model for the optional teacher explanation.
        content_dir: Folder with the content JSON files; empty means backend/data.
        default_lang: Content language when a request names none.
        engine_max_questions: Hard question budget per diagnostic session.
        engine_rules: Rule set for new sessions, ``v1`` or ``v2``.
        session_cookie_hours: How long a browser remembers its last session.
        session_cookie_secure: Send the session cookie over HTTPS only.
        django_secret_key: Django ``SECRET_KEY``. Nothing is signed with it
            (there are no logins or Django sessions), but Django needs one.
        django_allowed_hosts: Comma-separated ``Host`` values to accept;
            ``*`` (the default) accepts any host, like the FastAPI backend did.
        frontend_dist: Built frontend folder served at ``/``; empty means
            ``frontend/dist``. A missing folder means API-only mode.
        static_root: Where ``collectstatic`` publishes the built frontend for
            the reverse proxy; empty means ``backend/staticfiles``.
    """

    database_url: str = "sqlite:///./data/edubridge.db"
    llm_enabled: bool = False
    llm_api_key: str = ""
    llm_model: str = "claude-opus-5-5"
    content_dir: str = ""
    default_lang: str = "en"
    engine_max_questions: int = Field(default=24, ge=1, le=200)
    engine_rules: Literal["v1", "v2"] = "v2"
    session_cookie_hours: int = Field(default=24, ge=1, le=24 * 30)
    session_cookie_secure: bool = False
    django_secret_key: str = ""
    django_allowed_hosts: str = "*"
    frontend_dist: str = ""
    static_root: str = ""

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def content_path(self) -> Path:
        """Return the content folder; relative paths resolve against backend/."""
        if not self.content_dir:
            return BACKEND_DIR / "data"
        path = Path(self.content_dir)
        return path if path.is_absolute() else BACKEND_DIR / path

    @property
    def frontend_dist_path(self) -> Path:
        """Return the built-frontend folder; relative paths resolve against backend/."""
        if not self.frontend_dist:
            return REPO_DIR / "frontend" / "dist"
        path = Path(self.frontend_dist)
        return path if path.is_absolute() else BACKEND_DIR / path

    @property
    def static_root_path(self) -> Path:
        """Return the ``collectstatic`` target folder."""
        if not self.static_root:
            return BACKEND_DIR / "staticfiles"
        path = Path(self.static_root)
        return path if path.is_absolute() else BACKEND_DIR / path


settings = Settings()
