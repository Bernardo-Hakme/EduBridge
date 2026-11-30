# Shortcuts for the native (no Docker) setup. Windows: use the commands in
# README.md directly. Override the interpreter with `make setup PYTHON=python3.12`.

PYTHON ?= python3
VENV := backend/.venv
PY := $(VENV)/bin/python

.PHONY: help setup setup-prod frontend dev test parity lint format seed start

help:  ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-11s %s\n", $$1, $$2}'

setup:  ## Development setup: venv, runtime + dev packages, .env, database
	PYTHON=$(PYTHON) DJANGO_SETTINGS_MODULE=edubridge.settings.dev deploy/setup.sh --dev

setup-prod:  ## Production setup: runtime packages, built frontend, database
	PYTHON=$(PYTHON) deploy/setup.sh --frontend

frontend:  ## Install and build the frontend (frontend/dist)
	cd frontend && npm ci && npm run build

dev:  ## Run the development API on :8000 (start Vite separately)
	cd backend && .venv/bin/python manage.py runserver 8000

test:  ## Run the backend test suite (includes the FastAPI parity replay)
	cd backend && .venv/bin/python -m pytest

parity:  ## Only replay the recorded FastAPI traffic against Django
	cd backend && .venv/bin/python -m tests.parity.run --variant nodist --compare
	cd backend && .venv/bin/python -m tests.parity.run --variant dist --compare

lint:  ## Ruff lint and format check
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .

format:  ## Apply Ruff formatting
	cd backend && .venv/bin/ruff format .

seed:  ## Create the fictional demo cohort (DEMO)
	cd backend && .venv/bin/python manage.py seed

start:  ## Production server: migrate, collectstatic, Gunicorn on 127.0.0.1:8000
	deploy/start.sh
