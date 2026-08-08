.PHONY: install dev test lint api worker init-db openapi frontend frontend-build

install:
	python -m pip install -e .

dev:
	python -m pip install -e '.[dev,audio]'

test:
	pytest -q

lint:
	ruff check src tests

api:
	uvicorn dj_library.adapters.inbound.http.app:create_app --factory --reload

worker:
	djlib-worker run

init-db:
	djlib init-db

openapi:
	python scripts/export_openapi.py

migrate:
	alembic upgrade head

frontend:
	cd frontend && npm run dev

frontend-build:
	cd frontend && npm run build
