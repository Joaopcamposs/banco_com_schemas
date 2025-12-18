export COMPOSE_NAME=banco_com_schemas

docker-clean:
	docker system prune -f

compose:
	docker-compose -f docker-compose.yml --env-file .env -p $(COMPOSE_NAME) up --build -d

ruff:
	ruff format . && ruff check . --fix

install:
	uv sync

activate:
	uv venv

test-db-up:
	docker-compose -f docker-compose.test.yml up -d

test-db-down:
	docker-compose -f docker-compose.test.yml down

test: test-db-up
	sleep 5
	TEST_ENV=1 uv run pytest
	$(MAKE) test-db-down