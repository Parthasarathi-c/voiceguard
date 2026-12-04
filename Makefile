.PHONY: up down logs backend-test frontend-test lint build benchmark

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

backend-test:
	cd backend && pytest --cov=app --cov-report=term-missing

frontend-test:
	cd frontend && npm run typecheck && npm test

lint:
	cd backend && ruff check app tests scripts && ruff format --check app tests scripts

build:
	docker compose build

benchmark:
	cd backend && python scripts/benchmark.py --url http://localhost:8001 --total 100000 --concurrency 16
