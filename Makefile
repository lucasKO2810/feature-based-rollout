.PHONY: build test lint up down logs

build:
	docker build --target runtime -t flagsmith-python-poc .

test:
	python -m pytest

lint:
	python -m ruff check .

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f app flagsmith

