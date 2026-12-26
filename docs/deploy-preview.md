# Hosted preview (Lightsail VM)

Temporary public preview on one AWS Lightsail VM plus Lightsail PostgreSQL 16 in `ap-south-1`. Local desk stays [`dev.md`](dev.md) (`make demo`). GCP hosting notes stay in [`deploy-gcp.md`](deploy-gcp.md) until cutover.

Parent tracker: GitHub [#20](https://github.com/cheslav-zhur/smart-city-os/issues/20). This page is the U2 run path: `web` + `api` + live `sim`. Worker stays off.

Do not run current GCP Artifact Registry `:latest` images here. Those images still expect a Google ID token.

## Shape

| Piece | Preview |
|-------|---------|
| `web` | Caddy serves the console; `/api` → `API_UPSTREAM` |
| `api` | uvicorn on `127.0.0.1:8000` |
| `sim` | `python run.py --live` → `CITY_API_URL=http://127.0.0.1:8000` |
| `worker` | not started |
| Postgres | Lightsail managed PostgreSQL 16, public mode off |

Browser stays same-origin. No Google ID token. `DATABASE_URL` is a normal Postgres URL. Do not put the password or URL in git or chat.

Firewall today: VM ports 22 and 80. Set `web` `PORT=80`. HTTPS is later.

## Processes on the VM

Build images from this repo (not from Artifact Registry `:latest`). Exact install steps on the VM belong to the preview operator. The process contract:

```bash
# api — schema first
export DATABASE_URL=postgresql://city:PASSWORD@DB_HOST:5432/city
export PORT=8000
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000

# web
export PORT=80
export API_UPSTREAM=http://127.0.0.1:8000
# Caddy from apps/web image, or the same Caddyfile

# sim
export CITY_API_URL=http://127.0.0.1:8000
# leave CITY_API_ID_TOKEN unset
python run.py --live
```

Bind `api` to loopback so only `web` and `sim` on the VM reach it. Open the console at `http://<vm-ip>/`.

## What this preview does not do

- Worker is off: new cases still open; jobs queue; opinions stay empty. Approve/reject still work.
- No Go ingest on the VM. Live sim posts to the API, same as the old hosted sim.
- No dump/restore in this unit. History copy is a later operator step.
- GCP stays up until a separate cutover list.
