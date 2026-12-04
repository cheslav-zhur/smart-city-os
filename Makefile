# Thin wrappers over the documented commands. One Python venv: apps/api/.venv.
# Prefer explicit paths — do not rely on `activate`.

export DATABASE_URL ?= postgresql://city:city@postgres:5432/city
export AUDIT_ACTOR ?= demo-operator
# Local external ingest (Go edge). Sim/demo post here; API stays on :8000 for pytest.
export CITY_API_URL ?= http://127.0.0.1:8080
export API_UPSTREAM ?= http://127.0.0.1:8000
export INGEST_LISTEN ?= 127.0.0.1:8080
# Kafka-compatible brokers for ingest-bus (ADR 0010). Host → published 19092; Compose → redpanda:9092.
export KAFKA_BROKERS ?= 127.0.0.1:19092
export KAFKA_TOPIC ?= city.traffic.events

.PHONY: migrate api web sim worker ingest redpanda demo stop status test-api test-ingest openapi health-report

migrate:
	cd apps/api && .venv/bin/alembic upgrade head

api:
	cd apps/api && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

web:
	cd apps/web && pnpm dev

# Needs ingest listening on CITY_API_URL (make ingest or make demo).
sim:
	CITY_API_URL=$(CITY_API_URL) python apps/sim/run.py

worker:
	cd apps/api && .venv/bin/python -m app.worker

ingest:
	cd apps/ingest && PATH="/usr/local/go/bin:$$PATH" API_UPSTREAM=$(API_UPSTREAM) INGEST_LISTEN=$(INGEST_LISTEN) go run ./cmd/ingest

# Local Redpanda + topic city.traffic.events (ADR 0010). Does not cut over demo yet (U5).
# --wait only on the broker: redpanda-init is a one-shot (exit 0), and Compose --wait
# treats that exit as failure when the init service is listed.
redpanda:
	docker compose up -d --wait redpanda
	docker compose run --rm --no-deps redpanda-init

# One terminal: migrate, api/web/worker/ingest, wait, live sim via Go edge.
# Desk stays up until make stop. Logs: .local/demo/*.log
demo:
	bash scripts/run-demo.sh

stop:
	bash scripts/stop-demo.sh

# Live local runtime dashboard (pid + HTTP/TCP). Not engineering health.
# Open http://127.0.0.1:9876  (DEV_STATUS_PORT to override)
status:
	PYTHONUNBUFFERED=1 python3 scripts/dev_status.py

test-api:
	cd apps/api && .venv/bin/pytest

test-ingest:
	cd apps/ingest && PATH="/usr/local/go/bin:$$PATH" go test ./...

openapi:
	cd apps/api && .venv/bin/python scripts/dump_openapi.py
	cd apps/web && pnpm gen:api

# Snapshot pytest + vitest + tsc into .local/health/ (gitignored). Not the duty console.
health-report:
	PYTHONPATH=apps python3 -m health
