# 0010. Redpanda ingest bus (local)

- Status: Accepted
- Date: 2026-12-04

## Context

ADR 0009 placed a Go Ingest edge as a local HTTP door that forwarded into the duty API. North-star Intake still wants a **Bus** so facts do not share fate with the desk process. The edge exists; the next named brick is a durable log between the edge and the API — without north-star-as-a-bundle (schema registry, many consumers, hosted ingest).

## Decision

- Put **Redpanda** on the documented local demo/dev path between the Go ingest edge and the duty API (Kafka-compatible topic log).
- On that path the edge **publishes** accepted external events; HTTP success means **publish ack**, not desk persistence. A single Go **consumer** in the same `apps/ingest` module delivers topic payloads into existing `POST /events` semantics.
- Fail loud if the broker is unavailable at publish time (no local edge buffer). Duty API ingest stays reachable for tests and manual hits.
- Topic payloads carry the same event meaning as current HTTP ingest (no schema registry in this cut).
- This ADR does **not** authorize schema registry, replay/reread as a required acceptance bar, a second fan-out consumer, edge store-and-forward, NATS/RabbitMQ as this cut’s broker, Redis, stress-many-sims, GCP hosted ingest, or replacing Postgres `jobs` with the bus.
- Those remain later named cuts. This is not north-star-as-a-bundle.

## Consequences

ADR 0009 still owns the Ingest edge as the external HTTP door; this record authorizes the local bus that 0009 left for later. ADR 0003 still owns the Python desk stack. `docs/stack.md` and the north-star Intake row point here for the first bus slice. Execution units live in the ingest-bus cut plan (parent issue #18).
