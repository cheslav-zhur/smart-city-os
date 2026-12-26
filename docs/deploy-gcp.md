# Former hosted desk (GCP)

This path is retired. The public console is [http://13.232.16.43/](http://13.232.16.43/) ([`deploy-prod.md`](deploy-prod.md)). Snapshot: [`archive/gcp/`](archive/gcp/README.md). The old Cloud Run URL below returned 404 on 2026-12-26. The GCP trigger is disabled; root `cloudbuild.yaml` is removed. The archive keeps a copy.

**Former production console:** [https://web-llohwfu5ga-as.a.run.app](https://web-llohwfu5ga-as.a.run.app)

How **web** + **api** + **worker** + **live sim** are deployed. Local desk stays [`dev.md`](dev.md) (`make demo`). No ADR for this path yet.

Parent tracker: GitHub [#12](https://github.com/cheslav-zhur/smart-city-os/issues/12).

This is a **hosted desk shell**: public `web`, private `api`. **`worker` and `sim` are parked** (`min-instances=0`, [#14](https://github.com/cheslav-zhur/smart-city-os/issues/14)) — no live ingest / job loop until scaled back up. Console stays up; case list stays quiet without local sim or a manual ingest.

## What is hosted

| Piece | Now | Later |
|-------|-----|--------|
| `web` | Cloud Run, public URL; Caddy + token proxy → api | same |
| `api` | Cloud Run, **private** (compute SA invoker: web proxy + sim) | same |
| `worker` | Cloud Run, same `desk/api` image, `python -m app.worker`, **private**, **parked** `min-instances=0` (was always-on) | `min=1` + CPU always on when shift is on; optional `LLM_API_KEY` |
| `sim` | Cloud Run, `desk/sim` image, `python run.py --live`, **private**, **parked** `min-instances=0` | `min=1` + CPU always on when shift is on |
| Postgres | Cloud SQL `city-os` (Enterprise, `db-f1-micro`, `asia-southeast1`) | same |

## Project

| | |
|---|---|
| Project | `city-os-509403` (`city-os`) |
| Region | `asia-southeast1` (Singapore) |
| Artifact Registry | `desk` |
| Cloud Run | `web` (public), `api` + `worker` + `sim` (private) |
| Cloud SQL | `city-os` (connection `city-os-509403:asia-southeast1:city-os`) |
| DB role | `city` (same name as local) |
| Secrets | `city-os-db-password`, `city-os-database-url` (full URL for Run; do not put in git or chat), `city-os-github-deployments-token` (GitHub PAT for Deployments sidebar; do not put in git or chat) |

Images: `asia-southeast1-docker.pkg.dev/city-os-509403/desk/{web,api,sim}:<sha>` (`worker` reuses `api`).

## How `main` deploys

Push to `main` → Cloud Build (`cloudbuild.yaml`) → build/push `web` + `api` + `sim` → migrate → deploy `api` → deploy `worker` + `sim` + `web` (web/sim get the api URL).

### C4 Container — GCP deploy

Boxes are Cloud Run services (and SQL / secrets). This is where each process lives in prod, not the case-state sequence. Local runtime loop: [repo README](../README.md#c4-container--local-runtime).

```mermaid
flowchart TB
  browser[Browser]

  subgraph webSvc ["web · public · desk/web"]
    caddy[Caddy static Vite dist]
    proxy[token_proxy.py · ID token]
    caddy --- proxy
  end

  subgraph apiSvc ["api · private · desk/api"]
    uvicorn["uvicorn app.main:app"]
  end

  subgraph workerSvc ["worker · private · desk/api"]
    wloop["python -m app.worker · /health"]
  end

  subgraph simSvc ["sim · private · desk/sim"]
    slive["python run.py --live · /health"]
  end

  sql[(Cloud SQL city-os)]
  secret[Secret Manager city-os-database-url]

  browser -->|HTTPS / and /api| caddy
  proxy -->|API_UPSTREAM + Bearer| uvicorn
  slive -->|CITY_API_URL + CITY_API_ID_TOKEN| uvicorn
  uvicorn --> sql
  wloop --> sql
  uvicorn -.-> secret
  wloop -.-> secret
```

| Service | Image | Process | Auth / scale | Talks to |
|---------|-------|---------|--------------|----------|
| `web` | `desk/web` | Caddy + `token_proxy` | `allUsers`; scale-to-zero ok | private `api` via ID token |
| `api` | `desk/api` | `uvicorn` | private; compute SA has `run.invoker` | Cloud SQL + `DATABASE_URL` secret |
| `worker` | `desk/api` (same) | `python -m app.worker` | private; **parked** `min-instances=0` (flip to `1` + CPU always on for a live shift) | same DB (claims jobs) |
| `sim` | `desk/sim` | `python run.py --live` | private; **parked** `min-instances=0` (same flip) | private `api` `/events` via ID token |

Caddy keeps the browser on one origin (`/api` stripped). Local `make worker` / `make sim` leave `PORT` unset (no `/health`); Cloud Run sets `PORT` so probes pass.

## One-time (empty project)

APIs already enabled on this project: Run, SQL, Artifact Registry, Cloud Build, Secret Manager, Compute.

```bash
gcloud config set project city-os-509403

gcloud artifacts repositories create desk \
  --repository-format=docker \
  --location=asia-southeast1 \
  --description="Desk container images"

# Cloud Build SA needs push + Cloud Run deploy (replace PROJECT_NUMBER).
PROJECT_NUMBER="$(gcloud projects describe city-os-509403 --format='value(projectNumber)')"
RUNTIME_SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"
CLOUDBUILD_SA="${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com"

gcloud projects add-iam-policy-binding city-os-509403 \
  --member="serviceAccount:${CLOUDBUILD_SA}" \
  --role=roles/run.admin
gcloud projects add-iam-policy-binding city-os-509403 \
  --member="serviceAccount:${CLOUDBUILD_SA}" \
  --role=roles/artifactregistry.writer
gcloud iam service-accounts add-iam-policy-binding "${RUNTIME_SA}" \
  --member="serviceAccount:${CLOUDBUILD_SA}" \
  --role=roles/iam.serviceAccountUser

# Runtime needs Cloud SQL + secrets; Build SA needs to run jobs / read secrets for migrate.
# Trigger runs as RUNTIME_SA, so it also needs run.admin to set invoker IAM on api/web.
gcloud projects add-iam-policy-binding city-os-509403 \
  --member="serviceAccount:${RUNTIME_SA}" \
  --role=roles/cloudsql.client
gcloud projects add-iam-policy-binding city-os-509403 \
  --member="serviceAccount:${RUNTIME_SA}" \
  --role=roles/run.admin
gcloud secrets add-iam-policy-binding city-os-database-url \
  --member="serviceAccount:${RUNTIME_SA}" \
  --role=roles/secretmanager.secretAccessor
gcloud secrets add-iam-policy-binding city-os-database-url \
  --member="serviceAccount:${CLOUDBUILD_SA}" \
  --role=roles/secretmanager.secretAccessor

# App DB role (password from city-os-db-password) + DATABASE_URL secret with Unix socket host.
# Also: ALTER DATABASE city OWNER TO city; (once, as postgres)
```

2nd-gen GitHub connection + trigger `web-main` (name kept; builds web, api, worker, **and** sim):

```bash
gcloud builds connections create github github \
  --project=city-os-509403 \
  --region=asia-southeast1
# Follow the printed OAuth URL; wait until installationState.stage is COMPLETE.

gcloud builds repositories create smart-city-os \
  --remote-uri=https://github.com/cheslav-zhur/smart-city-os.git \
  --connection=github \
  --region=asia-southeast1 \
  --project=city-os-509403

gcloud builds triggers create github \
  --name=web-main \
  --repository=projects/city-os-509403/locations/asia-southeast1/connections/github/repositories/smart-city-os \
  --branch-pattern='^main$' \
  --build-config=cloudbuild.yaml \
  --region=asia-southeast1 \
  --project=city-os-509403 \
  --service-account=projects/city-os-509403/serviceAccounts/174386330501-compute@developer.gserviceaccount.com \
  --include-logs-with-status \
  --included-files='apps/**,cloudbuild.yaml'
```

Trigger only runs when a push to `main` touches `apps/**` or `cloudbuild.yaml` (docs-only commits do not redeploy). Force a full deploy anytime with `gcloud builds submit` or `gcloud builds triggers run web-main --branch=main`.

### GitHub Deployments sidebar (after Cloud Run)

After `deploy-web` / `worker` / `sim`, Cloud Build creates a GitHub **production** deployment pointed at the public `web` URL (repo sidebar → Deployments). Needs a PAT in Secret Manager; create it **before** the next build that includes this step, or the build fails resolving the secret.

1. GitHub → Settings → Developer settings → Fine-grained token (this repo only): **Deployments: Read and write**. Classic `public_repo` also works on a public repo.
2. Store the token (print once; do not paste into chat or commit):

```bash
# paste token into the prompt; do not echo into shell history if you can avoid it
read -s -p 'GitHub token: ' GITHUB_TOKEN && echo
printf '%s' "${GITHUB_TOKEN}" | gcloud secrets create city-os-github-deployments-token \
  --data-file=- \
  --project=city-os-509403
# later rotations:
# printf '%s' "${GITHUB_TOKEN}" | gcloud secrets versions add city-os-github-deployments-token --data-file=- --project=city-os-509403
unset GITHUB_TOKEN

PROJECT_NUMBER="$(gcloud projects describe city-os-509403 --format='value(projectNumber)')"
RUNTIME_SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"
gcloud secrets add-iam-policy-binding city-os-github-deployments-token \
  --member="serviceAccount:${RUNTIME_SA}" \
  --role=roles/secretmanager.secretAccessor \
  --project=city-os-509403
```

Manual deploy:

```bash
gcloud builds submit --config=cloudbuild.yaml --project=city-os-509403
```

## Build graph and caches (future)

**Parallel today.** `build-web` / `build-api` / `build-sim` start together (`waitFor: ["-"]` on api/sim). After migrate+deploy api, `deploy-worker` / `deploy-sim` / `deploy-web` run in parallel. Do not parallelize migrate with deploy api — schema must land first.

**Module caches: none in Cloud Build yet.** No remote pnpm/pip store, no Kaniko, no `--cache-from`, no BuildKit cache mounts in `cloudbuild.yaml`. Local Compose named volumes do not apply here.

What Docker layer cache can still help (only when the builder reuses layers):

| Image | Today | Later if builds feel slow |
|-------|--------|---------------------------|
| `web` | `package.json` + lock copied before `pnpm install` — lock-stable layers may hit | BuildKit `RUN --mount=type=cache` for the pnpm store; `--cache-from …/web:latest` |
| `api` | `COPY app` before `pip install` — any code change busts pip; `--no-cache-dir` | Copy only `pyproject.toml` → install → then `app`; BuildKit pip cache; `--cache-from …/api:latest` |
| `sim` | stdlib only — nothing to cache | — |

Optional speed (cost): `options.machineType` (e.g. `E2_HIGHCPU_8`) — faster CPUs, not a dependency cache.

## After deploy

| Service | URL | Notes |
|---------|-----|--------|
| `web` | https://web-llohwfu5ga-as.a.run.app | Public console (`allUsers`) |
| `api` | https://api-llohwfu5ga-as.a.run.app | Private — browser uses `/api` on `web` |
| `worker` | https://worker-llohwfu5ga-as.a.run.app | Private; `/health` only |
| `sim` | https://sim-llohwfu5ga-as.a.run.app | Private; `/health` only |

`/api/*` on `web` goes to private `api` via the token proxy. With `worker`/`sim` parked, nothing posts new incidents and jobs are not claimed until those services are scaled back up (or you ingest / run worker locally).

## Spend

Rough idle estimate for `city-os-509403` / `asia-southeast1` (list prices). Not a Billing invoice. Tracked in [#14](https://github.com/cheslav-zhur/smart-city-os/issues/14).

| Resource | Live shape | ≈ USD / mo (idle) |
|----------|------------|-------------------|
| Cloud Run `worker` | **parked** `min=0` (was always-on 1 vCPU) | ~0 |
| Cloud Run `sim` | **parked** `min=0` | ~0 |
| Cloud SQL `city-os` | `db-f1-micro` Enterprise, ALWAYS, PG16 | ~11 |
| Cloud SQL disk | 10 GB HDD | ~1 |
| Cloud SQL public IPv4 | enabled | ~7 |
| Cloud Run `web` + `api` | scale-to-zero | ~0–2 |
| Artifact Registry `desk` | ~0.4 GB | ~0 (free tier) |
| Job `api-migrate`, secrets, trigger `web-main` | on deploy / rare builds | pennies |
| **Total (worker+sim parked, SQL on)** | | **≈ 20–25** |

Was ~$130–140 with both always-on. **Tried / blocked earlier:** `--cpu=0.25` with always-allocated CPU (Cloud Run floor is 1 vCPU).

Also present: secrets `city-os-database-url`, `city-os-db-password`, `city-os-github-deployments-token`; Cloud Build trigger `web-main`.

Driver now: **Cloud SQL** (+ public IP). Unpark shift:

```bash
gcloud run services update worker --project=city-os-509403 --region=asia-southeast1 \
  --min-instances=1 --no-cpu-throttling
gcloud run services update sim --project=city-os-509403 --region=asia-southeast1 \
  --min-instances=1 --no-cpu-throttling
# and set min-instances=1 again in cloudbuild.yaml so the next main deploy keeps them up
```

Park SQL too when the whole project is idle:

```bash
gcloud sql instances patch city-os --activation-policy=NEVER --project=city-os-509403
```

Start SQL again: `--activation-policy=ALWAYS`.
