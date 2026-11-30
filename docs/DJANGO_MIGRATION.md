# Backend migration: FastAPI to Django

The backend was rewritten from FastAPI + SQLModel to Django 6.1 + Django REST
Framework. The goal was no visible change: the same endpoints, payloads, status codes,
headers, cookies, error texts, database schema and data. The frontend did not
change.

## What moved where

| Before (FastAPI) | Now (Django) |
|---|---|
| `app/main.py` (app factory, error handlers, lifespan, SPA mount) | `edubridge/settings/`, `edubridge/urls.py`, `edubridge/wsgi.py`, `app/apps.py` (content check), `app/startup.py` (tables), `app/api/exceptions.py`, `app/middleware.py`, `app/web/` |
| `app/routers/health.py`, `skills.py`, `cohorts.py`, `sessions.py`, `students.py`, `teacher.py` | `app/api/views/<same names>.py` (DRF `APIView`s), `app/api/urls.py` |
| Pydantic request models + FastAPI validation | `app/api/serializers.py` (DRF serializers that run the unchanged `app/schemas.py` models), `app/api/params.py` (query parameters), `app/api/request.py` (body parsing) |
| `response_model=...` | `app/api/serializers.response_data` + `app/api/renderers.CompactJSONRenderer` |
| `RequestLanguage` FastAPI dependency | `RequestLanguage.from_request(request)` (`app/i18n.py`) |
| `Response.set_cookie` / `delete_cookie` | `app/api/cookies.py` (same attributes and formatting) |
| SQLModel tables (`app/models.py`) | Django models with the same table, column, constraint and index names |
| `create_db_and_tables()` + `PRAGMA user_version` | migration `0001_initial` (original DDL) + `manage.py migrate` override (`app/management/commands/migrate.py`) |
| `Session` / `select()` / `commit()` in `diagnostic.py`, `seed.py` | Django ORM with `transaction.atomic()` around the same writes |
| `python -m app.seed`, `python -m app.sim` | unchanged commands, plus `manage.py seed`, `manage.py simulate` |
| FastAPI `/docs`, `/redoc`, `/openapi.json` | the same pages and document, saved byte for byte (`app/api/static_docs/`, `app/web/docs.py`) |
| `uvicorn app.main:app` | `manage.py runserver` (development), Gunicorn + systemd (+ optional Nginx) in production (`deploy/`) |

These modules did not change: `app/content/`, `app/engine/`, `app/brief.py`,
`app/llm.py`, `app/presenters.py`, `app/sim.py`, `app/schemas.py`,
`app/errors.py`. There were no background jobs, so Celery was not added. There
is no cache layer besides the in-process content cache, and there is no
authentication (see `docs/API.md`).

## Database

- `0001_initial` runs the exact DDL that SQLModel produced
  (`app/migrations/schema_v3.sql`) and stamps `PRAGMA user_version = 3`. Its
  state operations describe the same tables to Django, so
  `makemigrations --check` stays clean.
- An existing database from the FastAPI backend is adopted on the first
  `migrate`: its tables are recorded as migrated and no row is touched. The
  only addition is Django's `django_migrations` table. The previous backend
  can still open the file (rollback is possible).
- A database with another schema version is refused with the same message as
  before.
- Foreign keys use `on_delete=DB_CASCADE`, so deleting a student is the same
  single `DELETE` with the cascade done by SQLite.
- Timestamps are stored as naive UTC text, as before, and read back as aware
  UTC values. Django writes `2026-01-05 09:00:00` (no `.000000`) when the
  microseconds are exactly 0. SQLAlchemy read and wrote both forms, so
  ordering and reading are unaffected.

## How parity is verified

`backend/tests/parity/` holds a deterministic scenario: 249 requests without
a built frontend and 273 with one. They cover every endpoint, every error code,
validation messages, malformed bodies, content types, language negotiation,
cookies (set, resume, expire, forget), redirects, wrong methods, `HEAD`,
trailing slashes, the API docs, and static files with ETag, If-Modified-Since
and Range requests. It was recorded from the FastAPI backend before any code
changed (`golden/*.json.gz`), using UUIDs from a counter, a fixed clock and
seeded join codes.

`pytest` replays it against Django (`tests/parity/test_parity.py`). Every
status code, header (except `Date` and `Server`) and body must be identical,
and so must every row in the resulting database. The value of `expires=` on
deleted cookies is the current wall-clock time on both backends, so only its
format is compared. Other tests cover what the recording cannot capture:
`tests/test_http_edge_cases.py` and `tests/test_startup.py` (migrate,
adoption, refusal, seed, production settings, and a real Gunicorn boot through
`deploy/start.sh`).

## Differences below the API contract

- **Server and transport:** the `Server` header now says `gunicorn` instead of
  `uvicorn` (Nginx hides it). Connection handling is Gunicorn's `gthread`
  keep-alive.
- **Simultaneous duplicate answers:** if two identical submissions for a new
  item arrive at the same moment, the second one now returns the current
  state, as the endpoint documentation promises. Before, a database
  constraint error could escape and the second request got a 500. One request
  at a time behaves exactly as before.
- **Multi-range file requests** (`Range: bytes=0-1, 5-6` on built frontend
  files): the bytes are identical, but Starlette declared a `Content-Length`
  one byte too short, which made uvicorn abort the response. Django declares
  the correct length.
- **Development server only:** `manage.py runserver` treats a request body
  sent with no `Content-Type` at all as `text/plain`, which gives a 422.
  Gunicorn, like uvicorn, parses it as JSON. The frontend always sends
  `application/json`. `runserver` also serves `/static/` from the built
  frontend while `DEBUG` is on.
- **Behind the optional Nginx:** `/assets/*` files come from Nginx, with
  Nginx's own `ETag` format and a long `Cache-Control`. Missing assets and
  every other path still go to Django. Request bodies are limited to 1 MB
  there (`client_max_body_size`).
- **`DJANGO_ALLOWED_HOSTS`:** defaults to `*` (any `Host`, as before). If you
  restrict it, other hosts get a JSON 400.
