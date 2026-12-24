# Use > instead of tabs for command indentation.
.RECIPEPREFIX := >

.PHONY: help up down logs run migrate revision test lint format seed testdb stack stack-down stack-logs

help:
> @echo "make up                 start PostgreSQL and Mailpit"
> @echo "make down               stop containers (data is kept)"
> @echo "make logs               follow database logs"
> @echo "make run                start the API with auto-reload"
> @echo "make migrate            apply database migrations"
> @echo 'make revision m="message"  create a new migration'
> @echo "make test               run the tests"
> @echo "make lint               check code style (changes nothing)"
> @echo "make format             fix code style"
> @echo "make seed               create demo data (development only)"
> @echo "make stack              build and run all containers"
> @echo "make stack-down         stop everything"
> @echo "make stack-logs         follow the API logs"

# Start local development services.
up:
> docker compose up -d

# Stop containers without deleting database data.
down:
> docker compose down

# Follow PostgreSQL logs.
logs:
> docker compose logs -f db

# Run API locally.
run:
> cd server && uv run uvicorn app.main:app --reload

# Apply database migrations.
migrate:
> cd server && uv run alembic upgrade head

# Generate a migration.
revision:
> @test -n "$(m)" || (echo 'Usage: make revision m="what changed"'; exit 1)
> cd server && uv run alembic revision --autogenerate -m "$(m)"

# Run backend tests.
test:
> cd server && uv run pytest

# Check linting and formatting without changing files.
lint:
> cd server && uv run ruff check . && uv run ruff format --check .

# Automatically fix linting and formatting.
format:
> cd server && uv run ruff check . --fix && uv run ruff format .

# Create development demo data.
seed:
> cd server && uv run python -m scripts.seed_data

# Reserved for database-related tests.
testdb:
> cd server && uv run pytest -m db

# Build and start all Docker services.
stack:
> docker compose up -d --build

# Stop all Docker services.
stack-down:
> docker compose down

# Follow API container logs.
stack-logs:
> docker compose logs -f api
