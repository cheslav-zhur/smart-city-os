# GCP hosting archive

Snapshot of the Cloud Run hosted desk, taken 2026-12-26 for the AWS preview cut ([#20](https://github.com/cheslav-zhur/smart-city-os/issues/20)).

GCP is still the live public URL until cutover. Do not treat this folder as the current deploy path. Live copies stay at [`docs/deploy-gcp.md`](../../deploy-gcp.md) and repo-root [`cloudbuild.yaml`](../../../cloudbuild.yaml).

## What is here

| File | Source |
|------|--------|
| [`deploy-gcp.md`](deploy-gcp.md) | Copy of `docs/deploy-gcp.md` (relative links adjusted for this folder) |
| [`cloudbuild.yaml`](cloudbuild.yaml) | Copy of the root Cloud Build config |

Hosted images and the Google ID-token hop still live in the tree: `apps/api/Dockerfile`, `apps/web/Dockerfile`, `apps/web/Caddyfile`, `apps/web/entrypoint.sh`, `apps/web/token_proxy.py`, `apps/sim/Dockerfile`. Git history keeps older revisions. Those files are not duplicated here.

## Inventory (no secrets)

| | |
|---|---|
| Project | `city-os-509403` (`city-os`) |
| Region | `asia-southeast1` |
| Cloud SQL | `city-os` |
| Artifact Registry | `desk` |
| Cloud Run | `web` (public), `api` / `worker` / `sim` (private) |
| Migrate job | `api-migrate` |
| Trigger | `web-main` |
| Secret names | `city-os-db-password`, `city-os-database-url`, `city-os-github-deployments-token` |
| Live console | https://web-llohwfu5ga-as.a.run.app |
| Trackers | [#12](https://github.com/cheslav-zhur/smart-city-os/issues/12) hosted desk, [#14](https://github.com/cheslav-zhur/smart-city-os/issues/14) spend |

Do not put passwords, full `DATABASE_URL` values, or GitHub tokens in git or chat.

AWS preview run path: [`docs/deploy-preview.md`](../../deploy-preview.md).
