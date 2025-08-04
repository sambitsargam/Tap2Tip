.PHONY: help install dev-install test lint format clean run docker-build docker-run db-upgrade db-downgrade

# Default target
help: ## Show this help message
	@echo "Available targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# Installation
install: ## Install production dependencies
	pip install -r requirements.txt

dev-install: ## Install development dependencies
	pip install -r requirements.txt
	pip install pre-commit flake8 black mypy isort
	pre-commit install

# Development
run: ## Run the application locally
	python -m src.main

dev: ## Run the application in development mode
	DEBUG=true python -m src.main

# Database
db-upgrade: ## Run database migrations
	alembic upgrade head

db-downgrade: ## Rollback last database migration
	alembic downgrade -1

db-revision: ## Create a new database migration
	@read -p "Enter migration message: " message; \
	alembic revision --autogenerate -m "$$message"

# Testing
test: ## Run all tests
	pytest

test-cov: ## Run tests with coverage
	pytest --cov=src --cov-report=html --cov-report=term-missing

test-watch: ## Run tests in watch mode
	pytest-watch

# Code quality
lint: ## Run all linting tools
	flake8 src/ tests/
	mypy src/ --ignore-missing-imports
	black --check src/ tests/
	isort --check-only src/ tests/

format: ## Format code with black and isort
	black src/ tests/
	isort src/ tests/

# Security
security: ## Run security checks
	safety check
	bandit -r src/

# Cleanup
clean: ## Clean up temporary files
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type f -name ".coverage" -delete
	rm -rf htmlcov/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf build/
	rm -rf dist/

# Docker
docker-build: ## Build Docker image
	docker build -t tap2tip:latest .

docker-run: ## Run application in Docker
	docker-compose up -d

docker-stop: ## Stop Docker containers
	docker-compose down

docker-logs: ## View Docker logs
	docker-compose logs -f

docker-clean: ## Clean up Docker resources
	docker-compose down -v
	docker image prune -f

# Environment setup
setup: ## Initial project setup
	cp .env.example .env
	@echo "Please edit .env file with your configuration"

# Release
release-patch: ## Create patch release
	bump2version patch

release-minor: ## Create minor release
	bump2version minor

release-major: ## Create major release
	bump2version major

# Documentation
docs-serve: ## Serve documentation locally
	mkdocs serve

docs-build: ## Build documentation
	mkdocs build

# All-in-one targets
check: lint test ## Run all checks (lint + test)

ci: clean install check ## Run CI pipeline locally

deploy-staging: ## Deploy to staging environment
	@echo "Deploying to staging..."
	# Add your staging deployment commands here

deploy-prod: ## Deploy to production environment
	@echo "Deploying to production..."
	# Add your production deployment commands here
