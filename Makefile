# Every command line starts with ">" instead of a tab (avoids tab/space errors).
.RECIPEPREFIX := >
.PHONY: help up down logs run migrate revision test lint format seed testdb stack stack-down stack-logs
help:
> @echo "make up        start PostgreSQL"
> @echo "make down      stop PostgreSQL (data is kept)"
> @echo "make logs      follow database logs"
> @echo "make run       start the API with auto-reload"
> @echo "make migrate   apply database migrations"
> @echo "make revision m=\"message\"   create a new migration"
> @echo "make test      run the tests"
> @echo "make lint      check code style (changes nothing)"
> @echo "make format    fix code style"
> @echo "make seed      create demo data (development only)"
> @echo "make stack     build and run db + migrations + API in containers"
> @echo "make stack-down stop everything"
> @echo "make stack-logs follow the API logs"

up:
> docker compose up -d db

down:
> docker compose down

logs:
> docker compose logs -f db

run:
> cd server && uv run uvicorn app.main:app --reload

migrate:
> cd server && uv run alembic upgrade head

revision:
> @test -n "$(m)" || (echo 'Usage: make revision m="what changed"'; exit 1)
> cd server && uv run alembic revision --autogenerate -m "$(m)"

test:
> cd server && uv run pytest

lint:
> cd server && uv run ruff check . && uv run ruff format --check .

format:
> cd server && uv run ruff check . --fix && uv run ruff format .

seed:
> cd server && uv run python -m scripts.seed_data

stack:
> docker compose up -d --build

stack-down:
> docker compose down

stack-logs:
> docker compose logs -f api
