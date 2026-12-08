# 0009. Go ingest edge (local)

- Status: Accepted
- Date: 2026-12-03

## Context

North-star Intake is a door in front of the duty desk, not the desk itself. The repo forbids drive-by Kafka and microservices, but a named first edge is how the monolith grows without a learning sandbox. Domain rules and idempotency already live on the Python API.

## Decision

- Add a **Go** service under `apps/ingest` as the **local** external HTTP door for traffic events (Ingest edge).
- The edge is a **pipe**: forward `POST /events` to the existing FastAPI ingest. No second domain rule set, no idempotency ownership on the edge.
- Documented local demo/sim treat this URL as the public ingest entry; the API may stay reachable for tests.
- This ADR does **not** authorize a message broker, Redis, GCP hosted ingest through Go, edge-side validation beyond the pipe, or replacing the console `token_proxy`.
- Those remain later named cuts. This is not north-star-as-a-bundle.

## Consequences

ADR 0003 still owns the Python desk stack; this record extends the repo with one polyglot Intake process. `docs/stack.md` lists `apps/ingest`. The local message bus between this edge and the API is authorized separately by [ADR 0010](0010-redpanda-ingest-bus.md); Redis, many sims, and GCP hosted ingest remain later plans. Execution units for the edge lived in the go-edge cut plan.
