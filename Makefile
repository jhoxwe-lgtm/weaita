# Weaita POS - Makefile
# Usage: make <target>

.PHONY: help dev dev-frontend dev-backend dev-db build test lint format type-check db-migrate db-seed db-reset clean

# Default target
help:
	@echo "Weaita POS - Available commands:"
	@echo ""
	@echo "Development:"
	@echo "  make dev              - Start all services with docker-compose"
	@echo "  make dev-frontend     - Start only frontend (Vite dev server)"
	@echo "  make dev-backend      - Start only backend (FastAPI with reload)"
	@echo "  make dev-db           - Start only PostgreSQL and Redis"
	@echo ""
	@echo "Database:"
	@echo "  make db-migrate       - Run Alembic migrations"
	@echo "  make db-migrate-create - Create new migration (make db-migrate-create MSG='add field')"
	@echo "  make db-seed          - Seed database with initial data"
	@echo "  make db-reset         - Drop, create, migrate and seed database"
	@echo "  make db-backup        - Backup PostgreSQL database"
	@echo "  make db-restore       - Restore database from backup"
	@echo ""
	@echo "Testing:"
	@echo "  make test             - Run all tests (frontend + backend)"
	@echo "  make test-frontend    - Run frontend tests (Vitest + Playwright)"
	@echo "  make test-backend     - Run backend tests (Pytest)"
	@echo "  make test-coverage    - Run tests with coverage"
	@echo ""
	@echo "Code Quality:"
	@echo "  make lint             - Run linters (Ruff + ESLint)"
	@echo "  make format           - Format code (Ruff + Prettier)"
	@echo "  make type-check       - Type check (mypy + tsc)"
	@echo ""
	@echo "Build & Deploy:"
	@echo "  make build            - Build Docker images"
	@echo "  make build-frontend   - Build frontend Docker image"
	@echo "  make build-backend    - Build backend Docker image"
	@echo "  make deploy-staging   - Deploy to staging"
	@echo "  make deploy-prod      - Deploy to production"
	@echo ""
	@echo "Utilities:"
	@echo "  make logs             - View docker-compose logs"
	@echo "  make shell-backend    - Open shell in backend container"
	@echo "  make shell-db         - Open psql in database container"
	@echo "  make clean            - Clean up containers and volumes"

# Development
dev:
	docker-compose up --build

dev-frontend:
	cd frontend && npm run dev

dev-backend:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-db:
	docker-compose up -d postgres redis

# Database
db-migrate:
	docker-compose exec backend alembic upgrade head

db-migrate-create:
	@if [ -z "$(MSG)" ]; then echo "Usage: make db-migrate-create MSG='description'"; exit 1; fi
	docker-compose exec backend alembic revision --autogenerate -m "$(MSG)"

db-seed:
	docker-compose exec backend python scripts/seed.py

db-reset:
	docker-compose exec postgres psql -U weaita -d weaita -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
	$(MAKE) db-migrate
	$(MAKE) db-seed

db-backup:
	@mkdir -p backups
	docker-compose exec -T postgres pg_dump -U weaita weaita > backups/weaita_$(shell date +%Y%m%d_%H%M%S).sql

db-restore:
	@if [ -z "$(FILE)" ]; then echo "Usage: make db-restore FILE=backups/backup.sql"; exit 1; fi
	docker-compose exec -T postgres psql -U weaita -d weaita < $(FILE)

# Testing
test: test-frontend test-backend

test-frontend:
	cd frontend && npm run test

test-backend:
	docker-compose exec backend pytest -v

test-coverage:
	cd frontend && npm run test:coverage
	docker-compose exec backend pytest --cov=app --cov-report=html --cov-report=term

# Code Quality
lint:
	cd backend && ruff check .
	cd frontend && npm run lint

format:
	cd backend && ruff format .
	cd frontend && npm run format

type-check:
	cd backend && mypy app
	cd frontend && npm run type-check

# Build
build: build-frontend build-backend

build-frontend:
	docker build -t weaita-frontend:latest -f frontend/Dockerfile frontend --target production

build-backend:
	docker build -t weaita-backend:latest -f backend/Dockerfile backend --target production

# Deploy (placeholders)
deploy-staging:
	@echo "Deploy to staging not implemented yet"

deploy-prod:
	@echo "Deploy to production not implemented yet"

# Utilities
logs:
	docker-compose logs -f

shell-backend:
	docker-compose exec backend bash

shell-db:
	docker-compose exec postgres psql -U weaita -d weaita

clean:
	docker-compose down -v
	docker system prune -f

# Aliases
up: dev
down: clean