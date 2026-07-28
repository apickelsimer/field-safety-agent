.PHONY: test lint run docker-build deploy

test:
	uv run pytest tests/unit tests/integration

lint:
	uv run ruff check app tests

run:
	uv run uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload

docker-build:
	docker build -t field-workforce-safety-backend:latest .

deploy:
	./scripts/deploy_cloudrun.sh $${GCP_PROJECT_ID:-dynolab-ge} us-central1
