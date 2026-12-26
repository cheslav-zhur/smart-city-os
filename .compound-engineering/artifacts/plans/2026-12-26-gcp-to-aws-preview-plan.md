---
title: GCP to AWS prod - Plan
type: feat
date: 2026-12-26
topic: gcp-to-aws-prod
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: ceo-brief
execution: code
origin: docs/deploy-gcp.md
---

# GCP to AWS prod - Plan

## Goal Capsule

- **Objective:** Host the same duty desk loop on one AWS Lightsail VM: public `web`, local `api`, live `sim`, managed Postgres. This is the prod desk. While migrating, images come from `feat/gcp-to-aws`. Local `make demo` stays the daily path.
- **Means:** Drop the Cloud Run Google ID-token hop on the public `web`/`sim` path (KTD1–KTD3). Archive GCP hosting docs later. Point README/stack at the new URL only after the prod console is verified.
- **Authority:** Same product loop as MVP/v1. Hosting only. Parent epic [#20](https://github.com/cheslav-zhur/smart-city-os/issues/20).
- **Execution profile:** One unit at a time. Named tests with the code unit. Temporary GCP prod breakage is accepted. Do not create, dump, restore, or delete cloud resources from this repo.
- **Stop if:** local `make demo` or Go ingest routing changes; Kafka/map/microservices enter the diff; secrets land in git or chat. Units are listed on epic #20; do not open a unit issue unless the CTO asks.
- **Open blockers:** HTTPS, static IP, dump/restore, worker on the VM, and GCP shutdown stay later named cuts.

## Product Contract

### Summary

The AWS prod desk is one Ubuntu VM plus Lightsail PostgreSQL 16 in `ap-south-1`. Processes talk HTTP on the VM. The browser stays same-origin (`/api` → API). No Google ID token. GCP remains the documented live URL until cutover.

### Key Decisions

- **KTD1.** Hosted Caddy proxies `/api` straight to `API_UPSTREAM`. No `token_proxy`, no `metadata.google.internal`. `(session-settled: user-directed — chosen over keeping a dual Cloud Run token path: preview speed over GCP prod continuity)`
- **KTD2.** Hosted sim image does not set `CITY_API_ID_TOKEN`. Sim posts to `CITY_API_URL` with no `Authorization` header. `(session-settled: user-directed)`
- **KTD3.** Leave `token_proxy.py` and the optional ID-token branch in `apps/sim/run.py` in the tree unused by the hosted images. Do not spend this cut deleting dead Cloud Run helpers.
- **KTD4.** First prod cut runs `web` + `api` + live `sim`. Worker stays off; jobs may queue; opinions stay empty. `(session-settled: devops runbook)`
- **KTD5.** Do not run current Artifact Registry `:latest` images on the VM. Those images still expect Google identity.

### Scope

In: public `web`/`sim` without Google; short prod run doc; named tests.

Out: Lightsail create/delete; Cloud SQL dump; worker on VM; Go ingest on VM; HTTPS; README live-URL switch; GCP archive copies; new ADR.

## Units

### gcp-to-aws-U1 — Archive GCP hosting docs

- **Status:** done
- **Issue:** [#20](https://github.com/cheslav-zhur/smart-city-os/issues/20)
- Copy `docs/deploy-gcp.md` and `cloudbuild.yaml` into `docs/archive/gcp/` with a short README. Do not remove live paths.

### gcp-to-aws-U2 — Hosted web and sim without Google ID token

- **Status:** done
- **Issue:** [#20](https://github.com/cheslav-zhur/smart-city-os/issues/20)
- Caddy `/api` → `API_UPSTREAM` (default `http://127.0.0.1:8000`).
- Hosted sim image does not set `CITY_API_ID_TOKEN`.
- `docs/deploy-prod.md`: how to run `web` + `api` + live `sim` on the VM. Worker off.
- Named tests: Caddyfile proxies `API_UPSTREAM` and does not target `:8090`; sim POST has no `Authorization` when the token env is unset; existing token-on test stays.
- **Check:** `apps/api/.venv/bin/pytest apps/sim/tests/test_run.py`; `cd apps/web && pnpm exec vitest run caddyfile.test.ts`

### gcp-to-aws-U3 — Point repo docs at the prod URL

- **Status:** pending
- **Issue:** [#20](https://github.com/cheslav-zhur/smart-city-os/issues/20)
- After the prod console is verified, README / `docs/stack.md` / `docs/README.md` point at AWS. GCP stays in archive. Root `cloudbuild.yaml` leaves only after the GCP trigger is disabled.

## Issues

- Epic and unit list: [#20](https://github.com/cheslav-zhur/smart-city-os/issues/20)
- No separate unit issues for this cut.
