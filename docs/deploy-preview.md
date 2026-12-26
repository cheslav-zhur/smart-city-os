# Hosted preview (Lightsail VM)

Temporary public preview on one AWS Lightsail VM plus Lightsail PostgreSQL 16 in `ap-south-1`. Local desk stays [`dev.md`](dev.md) (`make demo`). GCP hosting notes stay in [`deploy-gcp.md`](deploy-gcp.md) until cutover.

Parent tracker: GitHub [#20](https://github.com/cheslav-zhur/smart-city-os/issues/20). This page is the preview run path: `web` + `api` + live `sim`. Worker stays off.

Do not run current GCP Artifact Registry `:latest` images here. Those images still expect a Google ID token.

## Shape

| Piece | Preview |
|-------|---------|
| `web` | Caddy serves the console; `/api` → `http://api:8000` |
| `api` | uvicorn on Compose DNS name `api`, port 8000; not published |
| `sim` | `python run.py --live` → `CITY_API_URL=http://api:8000` |
| `worker` | not started |
| Postgres | Lightsail managed PostgreSQL 16, public mode off |

Browser stays same-origin. No Google ID token. `DATABASE_URL` is a normal Postgres URL. Do not put the password or URL in git or chat.

Services talk on the Compose network by name. Do not use `127.0.0.1` between containers: that address is the container itself, not `api`.

Firewall today: VM ports 22 and 80. Compose publishes only `web` on host port 80. HTTPS is later.

## Compose on the VM

File: [`docker-compose.preview.yml`](../docker-compose.preview.yml). This is not the local `docker-compose.yml`.

On the VM, from a checkout of this repo:

```bash
cp .env.preview.example .env.preview
# edit DATABASE_URL; do not paste it into chat or git
docker compose -f docker-compose.preview.yml --env-file .env.preview up -d --build
```

`migrate` runs `alembic upgrade head` once, then `api` starts. Open the console at `http://<vm-ip>/`.

Build on a 2 GB VM is acceptable. Prefer building here over copying GCP Artifact Registry images.

Stop the preview without deleting the database:

```bash
docker compose -f docker-compose.preview.yml --env-file .env.preview down
```

## What this preview does not do

- Worker is off: new cases still open; jobs queue; opinions stay empty. Approve/reject still work.
- No Go ingest on the VM. Live sim posts to the API, same as the old hosted sim.
- No dump/restore in this unit. History copy is a later operator step.
- GCP stays up until a separate cutover list.
