.PHONY: install test api web build up down backup

install:
	python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
	cd web && npm ci

test:
	.venv/bin/python -m pytest -q

api:
	.venv/bin/uvicorn landrecord.api.main:app --reload --host 127.0.0.1 --port 8000

web:
	cd web && npm run dev

build:
	cd web && npm run build

up:
	docker compose up -d --build

down:
	docker compose down

backup:
	deploy/backup.sh
