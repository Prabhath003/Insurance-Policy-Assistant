# Developer entry points. Run `make help` for the list.
PY ?= python3
VENV ?= .venv
BIN := $(VENV)/bin
INDEX_DIR ?= web/public/data

.PHONY: help install lint format typecheck test validate build web-install web-dev web-test web-build ci clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  %-14s %s\n", $$1, $$2}'

install: ## Create .venv and install Python dev dependencies
	$(PY) -m venv $(VENV) && $(BIN)/pip install -U pip && $(BIN)/pip install -e ".[dev]"

lint: ## Check formatting and style
	$(BIN)/black --check src tests
	$(BIN)/flake8 src tests

format: ## Apply formatting
	$(BIN)/black src tests

typecheck: ## Strict mypy on the Python package
	$(BIN)/mypy

test: ## Python unit and integration tests
	$(BIN)/pytest -q

validate: ## Validate payer configs and corpora
	$(BIN)/policy-assistant validate

build: ## Build index JSON into web/public/data
	INDEX_DIR=$(INDEX_DIR) $(BIN)/policy-assistant build

web-install: ## Install web dependencies
	cd web && npm ci

web-dev: build ## Run the browser demo locally (http://localhost:5173)
	cd web && npm run dev

web-test: ## Web unit tests
	cd web && npm test

web-build: build ## Production web build (uses VITE_BASE_PATH if set)
	cd web && npm run build

ci: lint typecheck test validate build web-test web-build ## Everything CI runs, locally

clean: ## Remove build outputs
	rm -rf web/dist web/coverage $(INDEX_DIR)/*.json logs
