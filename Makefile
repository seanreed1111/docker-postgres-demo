.DEFAULT_GOAL := help
.PHONY: help setup env secrets sync config up down destroy ps logs \
        format lint typecheck test test-unit check build notes

help: ## Show this list
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

# --- first-time setup -------------------------------------------------------

setup: env secrets sync ## First-time setup: .env, secrets/ and the virtual env

env: ## Create .env from .env.example (keeps an existing .env)
	cp -n .env.example .env || true

secrets: ## Create secrets/db_password.txt (keeps an existing one)
	bash scripts/make-secrets.sh

sync: ## Install the project and its dependencies with uv
	uv sync

# --- the compose stack ------------------------------------------------------

config: ## Check compose.yaml and print nothing if it is valid
	docker compose config -q

up: ## Build and start api + db, wait until both are healthy
	docker compose up -d --build --wait

down: ## Stop and remove the containers, keep the database volume
	docker compose down

destroy: ## Stop and remove the containers AND the database volume
	docker compose down -v

ps: ## Show container status and health
	docker compose ps

logs: ## Follow the logs of both containers
	docker compose logs -f

notes: ## List the notes through the CLI
	uv run todo-api list

# --- code quality and tests -------------------------------------------------

format: ## Format the code with ruff
	uv run ruff format .

lint: ## Lint with ruff
	uv run ruff check .

typecheck: ## Type check with ty
	uv run ty check

test-unit: ## Run the unit tests (no Docker needed)
	uv run pytest -m "not integration"

test: ## Run all tests, including the Docker integration tests
	uv run pytest

check: ## The full gate: format, lint, type check, all tests
	uv run ruff format . && uv run ruff check . && uv run ty check && uv run pytest

build: ## Build the wheel and sdist into dist/
	uv build
