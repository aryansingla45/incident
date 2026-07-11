.PHONY: install test lint up down migrate seed

install:
	pip install -e ".[dev]"

test:
	python -m pytest tests/ -v --cov=src/incident --cov-report=term-missing

lint:
	ruff check src tests

up:
	docker compose up --build -d

down:
	docker compose down

migrate:
	alembic upgrade head

seed:
	python scripts/seed.py
