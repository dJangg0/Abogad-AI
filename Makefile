# Abogad-AI tasks. Run `make` to list them.

.DEFAULT_GOAL := help
.PHONY: help setup install db data dev stop test e2e

INGEST := cd backend && uv run python -m scripts.ingest_parquet

help: ## List the commands
	@grep -E '^[a-z0-9]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  make %-8s %s\n", $$1, $$2}'

setup: .env install data ## One-time: .env, dependencies, database, law data (about 20 min)
	@echo "Setup done. Start the app with: make dev"

.env:
	cp .env.example .env
	@echo "Created .env. Add GEMINI_API_KEY to it to enable chat answers."

install: ## Install backend (uv) and frontend (npm) dependencies
	cd backend && uv sync --extra embed --extra llm
	cd frontend && npm install && npx playwright install chromium

db: ## Start the database and wait until it is ready
	@./scripts/db.sh

data: db ## Download, check, load and embed the laws (safe to re-run)
	$(INGEST) download
	$(INGEST) audit
	$(INGEST) load
	$(INGEST) embed

dev: db ## Daily: start the database, backend and frontend together
	@./scripts/dev.sh

stop: ## Stop the database (your data is kept)
	docker compose stop db

test: ## Backend tests and frontend typecheck + build
	cd backend && uv run pytest
	cd frontend && npm run build

e2e: db ## Browser tests of the whole app (needs the law data; reuses make dev servers if running)
	cd frontend && npm run e2e
