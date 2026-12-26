# Prod desk (Lightsail VM)

**Prod console:** [http://13.232.16.43/](http://13.232.16.43/)

AWS Lightsail VM plus Lightsail PostgreSQL 16 in `ap-south-1`. This is the public prod desk. While the GCP move is in progress, images are built from `feat/gcp-to-aws`. The VM has no static IP yet; the address can change if the instance is stopped. Local desk stays [`dev.md`](dev.md) (`make demo`). Former GCP hosting notes: [`archive/gcp/`](archive/gcp/README.md).

Parent tracker: GitHub [#20](https://github.com/cheslav-zhur/smart-city-os/issues/20). This page is the prod run path: `web` + `api` + live `sim`. Worker stays off.

Do not run current GCP Artifact Registry `:latest` images here. Those images still expect a Google ID token. Prod images come from GHCR, built by [`.github/workflows/prod-images.yml`](../.github/workflows/prod-images.yml).

## Shape

| Piece | Prod |
|-------|------|
| `web` | Caddy serves the console; `/api` → `http://api:8000` |
| `api` | uvicorn on Compose DNS name `api`, port 8000; not published |
| `sim` | `python run.py --live` → `CITY_API_URL=http://api:8000` |
| `worker` | not started |
| Postgres | Lightsail managed PostgreSQL 16, public mode off |

Browser stays same-origin. No Google ID token. `DATABASE_URL` is a normal Postgres URL. Do not put the password or URL in git or chat.

Services talk on the Compose network by name. Do not use `127.0.0.1` between containers: that address is the container itself, not `api`.

Firewall today: VM ports 22 and 80. Compose publishes only `web` on host port 80. HTTPS is later.

## Images

Push to `feat/gcp-to-aws` publishes three `linux/amd64` images:

- `ghcr.io/cheslav-zhur/smart-city-os-api`
- `ghcr.io/cheslav-zhur/smart-city-os-web`
- `ghcr.io/cheslav-zhur/smart-city-os-sim`

Each image gets three tags: the commit SHA, the branch name with `/` replaced by `-` (`feat-gcp-to-aws`), and `prod`. The VM pulls `prod` by default. Pin a SHA to roll back. Do not rely on `:latest`. A pull request builds the same images and does not push them.

`migrate` uses the `api` image. After the first publish, the GHCR packages must be public so the VM can `docker compose pull` without a registry token. Do not put `DATABASE_URL` in the workflow.

## Compose on the VM

File: [`docker-compose.prod.yml`](../docker-compose.prod.yml). This is not the local `docker-compose.yml`.

On the VM, from a checkout of this repo:

```bash
cp .env.prod.example .env.prod
# edit DATABASE_URL; do not paste it into chat or git
# optional: set PROD_IMAGE_TAG to a commit SHA
docker compose -f docker-compose.prod.yml --env-file .env.prod pull
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d
```

Do not pass `--build`. The VM pulls images; GitHub Actions builds them.

`migrate` runs `alembic upgrade head` once, then `api` starts. Open the console at `http://<vm-ip>/`.

If the database password is URL-encoded and contains `%`, Alembic used to treat `%` as ConfigParser interpolation. The API image doubles `%` before migrate. Do not print the password or URL.

Stop prod without deleting the database:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod down
```

## What this prod path does not do yet

- Worker is off: new cases still open; jobs queue; opinions stay empty. Approve/reject still work.
- No Go ingest on the VM. Live sim posts to the API, same as the old hosted sim.
- No dump/restore in this unit. History copy is a later operator step.
- GCP stays up until a separate cutover list.
- No SSH deploy from GitHub Actions.
