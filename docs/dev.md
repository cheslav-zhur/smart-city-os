# Development

How to run the desk locally. Why Compose plus a container: [ADR 0004](adr/0004-dev-environment.md).

Reopen the folder in a container (Cursor: **Dev Containers: Reopen in Container**). Compose starts Postgres 16 and a workspace with Python 3.12, Node 24, and Go 1.23 (Ingest edge). `gh` comes from the Dev Containers `github-cli` feature and uses host `GH_TOKEN`.

`DATABASE_URL` is `postgresql://city:city@postgres:5432/city` (the desk). API pytest uses `city_test` on the same Postgres ([ADR 0008](adr/0008-api-tests-use-city-test.md)). Copy `.env.example` to `.env` at the **repo root** when you add a model key (`LLM_API_KEY`, optional `LLM_BASE_URL` / `LLM_MODEL`). Optional `LOG_LEVEL` (default `INFO`) for worker ops logs via structlog — not the product audit trail. API and worker Settings load that file (process env still overrides). The **worker** fills opinions from the key; the API does not. The desk must still run with no key (empty opinions, approve/reject still work).

Web packages: **pnpm**. Named volumes keep pip / pnpm / uv caches across container rebuilds. Image layers cache apt, Node, and pnpm until the Dockerfile changes.

## First-time setup (inside `dev`)

One Python venv only — `apps/api/.venv`. Prefer explicit `.venv/bin/…` paths (no `activate`). Sim stays stdlib; no second venv.

```bash
cp .env.example .env
cd apps/api && python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
cd ../web && pnpm install
cd ../..
make migrate
```

## Daily commands

| Goal | Command |
|------|---------|
| Migrate | `make migrate` |
| API (reload) | `make api` |
| Console | `make web` |
| Simulator (canned tape once, via Go edge) | `make sim` (needs ingest up) |
| Go Ingest edge (`:8080` → API `:8000`) | `make ingest` |
| Redpanda bus (Kafka API on host `:19092`) | `make redpanda` |
| Worker (opinions) | `make worker` |
| Whole desk + live stream | `make demo` |
| Stop `make demo` processes | `make stop` |
| Live local services dashboard | `make status` → http://127.0.0.1:9876 |
| API tests | `make test-api` (hits API `:8000` directly) |
| Ingest edge tests | `make test-ingest` |
| Regen console API client | `make openapi` |
| Engineering health snapshot | `make health-report` |

Open the console at the forwarded port **5173**. Daily: `make api`, `make web`, `make worker`, and `make ingest` in terminals, then `make sim` / `python apps/sim/run.py --live` (default `CITY_API_URL=http://127.0.0.1:8080`). Or one terminal: **`make demo`** (migrate → api/web/worker/ingest → wait → live sim through Go). `make stop` kills api, web, worker, ingest, and the live sim. Do not also start the Compose `api`/`web`/`worker`/`ingest` services on the same ports. The worker can run with no `LLM_API_KEY` (empty opinions, approve/reject still work). External local ingest is the Go edge ([ADR 0009](adr/0009-go-ingest-edge.md)). The Redpanda bus between edge and API is authorized by [ADR 0010](adr/0010-redpanda-ingest-bus.md). Bring the broker up with **`make redpanda`** (Compose service `redpanda`, host Kafka API `127.0.0.1:19092`, topic `city.traffic.events`). Env for later publish/consume units: `KAFKA_BROKERS` (default `127.0.0.1:19092`), `KAFKA_TOPIC` (default `city.traffic.events`). Demo/sim hard cutover through the bus is still later in the ingest-bus cut (U5). Schema registry, replay acceptance, and GCP ingest through Go remain later cuts.

`make health-report` writes a **snapshot** under `.local/health/` (gitignored). Spec: [`engineering-health.md`](engineering-health.md). Open `index.html` in a browser. Not live desk state, not an operator screen.

`make status` starts a **live** loopback page at http://127.0.0.1:9876 (`DEV_STATUS_PORT` to override). It polls `.local/demo/*.pid` plus HTTP/TCP probes for api / ingest / web / worker / sim / postgres. Not engineering health; not the duty console. Worker and sim only show as up when started via `make demo` (no listen port of their own).

API and sim tests run on GitHub Actions (`.github/workflows/ci.yml`) for `main` and pull requests. No live LLM in CI. Web vitest is not in CI yet; the health page marks that check as **missing**.

## Demo path (Compose profile)

After first-time setup (venv + `pnpm install`), from the repo root inside `dev`:

```bash
make demo
```

That migrates, starts api / web / worker / ingest, waits for API and ingest `/health`, then starts the live sim against **`http://127.0.0.1:8080`**. Console: http://localhost:5173. Unique incidents keep arriving until **`make stop`**, which kills the sim and the four services. `make sim` stays the one-shot mixed tape (still via the Go edge URL).

Compose profile (host, not together with `make api` / `make web` on the same ports):

```bash
docker compose --profile demo up postgres api worker web ingest
CITY_API_URL=http://127.0.0.1:8080 make sim
```

`make sim` here is still the canned tape fixture, not the live loop. For a live shift use **`make demo`** (or `CITY_API_URL=http://127.0.0.1:8080 python apps/sim/run.py --live` with ingest already up).

Open http://localhost:5173 → case card (two opinion slots + audit) → approve or reject → an operator row appears in audit on the card.

`api` / `web` / `worker` reuse the same image as `dev` (no second Python toolchain). `ingest` builds from `apps/ingest/Dockerfile`. They are for the demo path only; daily work stays in `dev` + Makefile. Domain ingest never waits on the model; the Go edge only forwards.
