# Stack

What is in the repo today. **Why** a choice landed → [`adr/`](adr/README.md) (do not duplicate decisions here). How to run → [`dev.md`](dev.md).

Layout: `apps/api` · `apps/web` · `apps/sim` · `apps/ingest` (local Go Ingest edge, [ADR 0009](adr/0009-go-ingest-edge.md)) · `apps/health` (engineering snapshot, not the desk).

## API / worker

| Piece | Choice |
|-------|--------|
| Language | Python 3.12 |
| HTTP | FastAPI + Uvicorn |
| ORM / migrations | SQLAlchemy + Alembic |
| DB driver | psycopg |
| Settings | pydantic-settings |
| Job queue | Postgres job table (same DB); worker in `app.worker` |
| Ops logs | structlog (not the product audit trail) |

Domain ingest (idempotency, kinds, occupancy) stays on the API and does not wait on the model. On the documented local path, external producers post to the Go Ingest edge ([ADR 0009](adr/0009-go-ingest-edge.md)); the first bus cut places Redpanda between that edge and the API ([ADR 0010](adr/0010-redpanda-ingest-bus.md)). The worker claims jobs and fills opinions asynchronously.

## AI

| Piece | Choice |
|-------|--------|
| Graph | LangGraph — dispatcher → critic (`StateGraph`) |
| Tools | langchain tools + allowlist; drone status only after human confirm in app code |
| Chat model | one LLM gateway via `langchain-openai` (`ChatOpenAI`-compatible); key optional |
| Playbooks | markdown files the graph can search |
| Without a key | desk still runs — empty opinions, approve/reject + audit work |

Proposal ≠ execute. Model/tool calls land in audit as data.

## Data

| Piece | Choice |
|-------|--------|
| Store | PostgreSQL 16 |
| Domain tables | events, cases, jobs, audit (and related) |
| Vector search | not default; files first, `pgvector` in the same Postgres only if needed later |

## Console

| Piece | Choice |
|-------|--------|
| UI | React 19 + TypeScript |
| Bundler | Vite |
| Package manager | pnpm |
| Data fetching | TanStack Query |
| API client | orval from FastAPI OpenAPI → generated React Query hooks ([ADR 0007](adr/0007-console-openapi-client.md)) |
| Styles | Tailwind CSS v4 |
| Shape | list / case card / decide — not a map, not a chat |

## Ops / quality

| Piece | Choice |
|-------|--------|
| Local | Dev Container + Docker Compose (`postgres`, `dev`, `redpanda` [ADR 0010]; demo profile for `api`/`web`/`ingest`) |
| Hosted | GCP `city-os-509403`, Cloud Run `web`/`api`/`worker`/`sim` from `main` ([`deploy-gcp.md`](deploy-gcp.md)); Cloud SQL `city-os` |
| Simulator | stdlib script (`make sim`) — not IoT |
| API tests | pytest (+ httpx) against Postgres `city_test` ([ADR 0008](adr/0008-api-tests-use-city-test.md)); CI on `main` / PRs |
| Console tests | vitest locally; not in CI until the console thickens |
| Engineering health | [`engineering-health.md`](engineering-health.md) — `apps/health` snapshot; not the duty console |

## Explicitly not here

Redis · Kafka · a microservices split of the desk · separate vector DB · SSO · PostGIS · drone fleet SDK · citizen app.

The local Go Ingest edge ([ADR 0009](adr/0009-go-ingest-edge.md)) and Redpanda ingest bus ([ADR 0010](adr/0010-redpanda-ingest-bus.md)) are named Intake cuts, not that list. Schema registry, topic replay acceptance, Redis, fan-out consumers, and hosted GCP ingest through Go remain later named cuts.

If something above changes as a decision, write or supersede an ADR — then refresh this page to match.
