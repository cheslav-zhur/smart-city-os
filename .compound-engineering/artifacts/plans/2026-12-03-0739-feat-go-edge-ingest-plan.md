---
title: Go edge ingest - Plan
type: feat
date: 2026-12-03
topic: go-edge-ingest
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
origin: docs/scope/03-north-star.md
---

# Go edge ingest - Plan

## Goal Capsule

- **Objective:** Local external traffic facts enter through a Go intake door and still land in the existing duty desk (cases, console) with no change to operator HITL behavior.
- **Means:** `apps/ingest` stdlib HTTP forwarder into today's Python `POST /events` on the local run path (KTD1–KTD4); ADR + docs authorize that edge (KTD5).
- **Authority:** `docs/scope/03-north-star.md` for Edge/Intake identity; duty loop and idempotent ingest remain owned by the existing API / v1 plans. Broker, Redis, stress sims, hosted ingest are not active scope.
- **Execution profile:** Standard. Named Go tests with the service unit; domain pytest stays on the API. Prefer red-first on the forwarder test. One unit at a time; CTO names the next unit. Go toolchain / image installs wait for explicit CTO ok.
- **Stop if:** a broker, Redis, GCP ingest wire, edge domain validation, or console `token_proxy` rewrite enters the diff; learning/sandbox-only paths replace `apps/ingest`; HITL/drone rules change.
- **Tail ownership:** Parent chat executes named units. Status lives in this file. Do not mark units done without a unit commit.
- **Open blockers:** None for planning. Before U2 code that needs Go on the machine/image: CTO ok to install the pinned toolchain (see Implementation constraints).

**Product Contract preservation:** Product Contract unchanged (stable R/A/F/AE IDs). Planning sections added below.

## Product Contract

### Summary

Add a product Go ingest edge on the local path: sim and demo send events to Go; Go is a pipe into the current API; Postgres and the console behave as today. Docs state that external ingest goes through Go and that a message broker and GCP wiring are later cuts.

### Problem Frame

The duty desk already accepts events on the Python API. Growing toward north-star Intake needs a real edge in-repo, not a learning folder, without replacing the desk or introducing a broker yet. Operators should not see a different HITL story while the entry door moves.

### Key Decisions

- **Dedicated Go intake service (approach A)** over optional sidecar or hard-closed API. `(session-settled: user-directed — chosen over stricter API lockdown and over docs-only soft edge: clear Intake brick)` Governs R1, R2, R5.
- **Pipe only** — no second copy of domain validation or idempotency on the edge. `(session-settled: user-approved — chosen over light edge validation: single source of truth stays the API)` Governs R3, R4.
- **All external ingest through Go** as the product rule for this cut's local world. `(session-settled: user-directed — chosen over sim-only or demo-only routing)` Governs R2, R7.
- **Local only** — GCP hosted ingest is a later cut. `(session-settled: user-directed — chosen over local+GCP in one cut)` Governs R6, Scope Boundaries.
- **Success includes docs** that name Go as the external door and point at broker/GCP next. `(session-settled: user-directed — chosen over demo-only or mandatory Go e2e auto-test as the readiness bar)` Governs R7, R8.
- **Product tree, not learning folders.** `(session-settled: user-directed — chosen over labs/sandbox paths)` Governs R1.

### How This Work Fits Together

<!-- ce-section: work-relationships -->

This plan owns **local Go edge ingest** only. The broader north-star practice path (broker, Redis, many sims) is the current understanding, not a committed roadmap.

- Message broker between edge and desk — **Depends on** this edge existing; **Enables** buffering and fan-out under load. Not in this plan.
- Redis hot counters / limits — **Can proceed independently of** this plan once a load story exists; natural after broker or stress harness.
- Stress with many sims — **Depends on** a stable ingest door (this edge and/or broker); not in this plan.
- GCP hosted ingest through Go — **Depends on** this local edge shape; explicit later cut.
- Console `token_proxy` — **Can proceed independently of** this plan; it is browser→API auth, not event ingest.

### Actors

- A1. Simulator — posts traffic facts over HTTP; never writes the database.
- A2. Go ingest edge — accepts external event HTTP and forwards to the duty API unchanged in meaning.
- A3. Duty API — persists events, opens cases, enqueues jobs; remains source of idempotency and rules.
- A4. Duty operator — unchanged: list, card, Send/Dismiss; does not configure the edge.

### Key Flows

- F1. External event via Go
  - **Trigger:** Simulator (or other external client on the local path) posts an event to the Go edge.
  - **Actors:** A1, A2, A3
  - **Steps:** Go accepts the request; forwards the same event meaning to the duty API; API persists and applies existing rules.
  - **Outcome:** Event in Postgres; case/job behavior unchanged from today's direct API ingest.
  - **Covered by:** R1, R2, R3, R4
- F2. Duplicate event_id
  - **Trigger:** Same `event_id` posted again through Go.
  - **Actors:** A2, A3
  - **Steps:** Forward to API; API treats as duplicate as today.
  - **Outcome:** One event row; no double-open from the duplicate alone.
  - **Covered by:** R4
- F3. Operator shift unchanged
  - **Trigger:** A case opened from an event that arrived via Go.
  - **Actors:** A4, A3
  - **Steps:** Console shows list/card; Send/Dismiss as today.
  - **Outcome:** No new operator steps for the edge.
  - **Covered by:** R5

```mermaid
flowchart LR
  sim[Simulator] --> goEdge[Go ingest edge]
  goEdge --> api[Duty API]
  api --> db[(Postgres events/cases)]
```

### Requirements

**Edge presence**

- R1. A Go ingest service exists in the product tree (not a learning/sandbox-only path) and runs on the local demo/dev path this cut documents.
- R2. On that local path, external event producers used by the documented demo/sim flow send to the Go edge rather than treating the duty API as the public ingest URL.

**Pipe semantics**

- R3. The edge forwards event payloads to the existing duty ingest without applying a second domain rule set (kinds, collapse, occupancy stay in the API).
- R4. Idempotency on `event_id` and case-opening behavior remain the duty API's responsibility; results after a Go hop match direct API ingest for the same payload.

**Desk unchanged**

- R5. Duty operator flows (list, card, Send/Dismiss, drone stub rules) do not gain new edge-specific steps or statuses.

**Local cut boundary**

- R6. This cut does not require hosted GCP sim/api wiring through Go.

**Documentation**

- R7. Docs state that external ingest on the local path goes through the Go edge.
- R8. Docs (including an ADR and a short horizon/stack pointer as needed for repo rules) authorize this first Go ingest edge and name message broker and GCP ingest as later cuts—not part of this delivery.

### Acceptance Examples

- AE1. Local sim/demo posts via Go; an opening sequence still creates at most one open case as today. Covers R2, R4, R5.
- AE2. Duplicate `event_id` through Go yields one stored event (API duplicate semantics). Covers R4.
- AE3. Docs name Go as the external local ingest door and point at broker and GCP as next cuts. Covers R7, R8.

### Success Criteria

Documented local demo/sim path runs through Go; console still works the duty loop; R7/R8 docs landed; existing API ingest tests remain meaningful for domain rules.

### Scope Boundaries

**In this plan**

- Go ingest edge as pipe; local sim/demo routing; authorization docs/ADR; desk behavior preserved.

**Deferred for later**

- Message broker between edge and API.
- Redis counters/limits.
- Stress harness with many sims.
- GCP/Cloud Run ingest through Go.
- Hard-closing every direct host hit to API `POST /events` (honesty via docs/demo in this cut; enforcement later if needed).
- Edge-side validation beyond being a pipe.
- Replacing console `token_proxy` with Go.

**Outside this product's identity for this cut**

- Implementing north-star as a bundle (Kafka + many services + map).
- Model/HITL tool changes; flight without confirm.

### Dependencies / Assumptions

- Duty API `POST /events` and sim HTTP poster remain the persistence and producer patterns.
- Repo hard rule against drive-by microservices is satisfied by R8 in the same delivery, not by skipping authorization.
- Direct API access for pytest/debug may remain on port 8000 while demo/sim use the Go URL.

### Outstanding Questions

**Deferred to Planning** — resolved in Planning Contract (KTD1–KTD5). No product blockers remain.

### Sources / Research

- Grounding: no Go services in repo today; ingest is FastAPI `POST /events`; sim posts HTTP only; `token_proxy` is console-only.
- `docs/scope/03-north-star.md` — Edge / Intake rows.
- `AGENTS.md` — no Kafka/microservices unless horizon/ADR path allows; north-star not a bundle.
- Prior cuts: v1 duty desk and live-shift — domain ingest and occupancy already shipped.

---

## Planning Contract

### Key Technical Decisions

- KTD1. Home the service at `apps/ingest` (`cmd/ingest`, `internal/…`, `go.mod`). `(session-settled: user-directed — chosen over apps/gateway and apps/edge: name matches Ingest edge)` Instantiates R1.
- KTD2. HTTP stack is Go **stdlib only** (`net/http` ServeMux) — no chi/gin/echo. `(session-settled: user-approved — chosen over chi: pipe does not need a router framework)` Instantiates R3.
- KTD3. Edge listens on **8080** by default; duty API stays on **8000**. Env: `INGEST_LISTEN` (optional), `API_UPSTREAM` (required, e.g. `http://127.0.0.1:8000`). Demo/sim set `CITY_API_URL` to the ingest base (no `/events` suffix change — sim already appends `/events`). Instantiates R2, R6.
- KTD4. Forward `POST /events` (and only that path in this cut): copy method, body, and Content-Type; strip hop-by-hop headers; return upstream status and body. Other paths → 404. No JSON parse of the event domain. Instantiates R3, R4.
- KTD5. Authorization docs: next ADR **0009** — first Go ingest edge on the local path; does not unlock Kafka/microservices bundle. Touch `docs/adr/README.md`, a one-line pointer in `docs/stack.md` and/or `docs/scope/03-north-star.md`, plus `README.md` / `docs/dev.md` for the run path. Instantiates R7, R8.
- KTD6. Optional Compose: `ingest` service under profile `demo` with `apps/ingest/Dockerfile` (multi-stage). Makefile/`scripts/run-demo.sh` must start ingest before live sim and point `CITY_API_URL` at it; `make stop` kills ingest too. API host port 8000 may stay published for pytest. Instantiates R1, R2.
- KTD7. Pin Go **1.23.x** in `go.mod` and Dockerfile base tags when the CTO okays toolchain install. No third-party Go modules in this cut.

### Technical Design (directional)

```text
sim  --CITY_API_URL-->  :8080 apps/ingest  --API_UPSTREAM-->  :8000 apps/api  --> Postgres
```

- Handler: read body → `http.NewRequestWithContext` to `{API_UPSTREAM}/events` → copy response.
- `/health` on ingest (200) so demo wait scripts can probe the edge if useful; keep trivial.
- Tests: `httptest` fake upstream asserting path/body/status round-trip; no Postgres in Go tests.

### System-Wide Impact

- New language in repo: Go under `apps/ingest`; CI may need a Go job for `go test` (U2/U3).
- Devcontainer/Dockerfile likely gains Go toolchain after CTO ok (ADR 0004 territory — note in ADR 0009 or a follow-up if the image change is durable).
- Demo process set grows: ingest pid alongside api/web/worker/sim.
- `CONCEPTS.md` already defines Ingest edge — keep docs aligned; do not invent a second name.

### Risks and Dependencies

- Forgetting to point sim at 8080 leaves “docs say Go” while tape still hits API — verify Makefile/demo env in U2.
- Installing Go without CTO ok violates repo security rules — gate toolchain units.
- ADR 0003 lists Python stack only — 0009 must explicitly extend without pretending MVP stack always included Go.
- Dual URLs (8000 vs 8080) confuse operators — docs must show one external ingest URL for demo.

### Assumptions

- Sim keeps posting JSON fields unchanged (`event_id`, `segment`, `speed`, `kind`, `recorded_at`).
- No new Python or JS packages.
- Parent GitHub issue opens when the CTO names the cut; unit issues only when named.

### Implementation constraints

- Cut name: **go-edge**. Plan-local ids `U1`–`U3`. Commits: `go-edge-U1` … `feat(dev|docs|…): go-edge-U…`.
- One unit at a time. Talk at the unit boundary before writing it.
- Before starting a unit: if that unit has no GitHub issue, say so and wait. Do not open issues unasked.
- Do not install Go or apt packages until the CTO says ok / go ahead.
- Do not add Kafka, Redis, microservices beyond this single ingest edge.
- Existing API pytest remains the domain contract; do not require all ingest tests to route through Go.

### Sequencing

U1 authorize (ADR/docs pointer) → U2 Go pipe + tests (needs toolchain ok) → U3 local run path (Makefile/demo/Compose/docs). U1 can land before Go is installed. U3 depends on U2 binary existing.

### Sources and Research

- Sim URL: `apps/sim/run.py` — `CITY_API_URL`, POST `{base}/events`.
- Demo: `scripts/run-demo.sh`, `Makefile` `demo` / `stop`.
- Stack lock: `docs/adr/0003-mvp-stack.md`; horizons `docs/adr/0001-scope-horizons.md`.
- Next free ADR id: **0009** (`docs/adr/README.md`).

---

## Implementation Units

GitHub issues are an index. Status stays in this file. Cut name: **go-edge**.

Parent cut: [#15](https://github.com/cheslav-zhur/smart-city-os/issues/15). Open a unit issue only when the CTO names that unit. Unit commits may reference `#15`; use `Closes #n` only for a dedicated unit issue. Mark **Status** here in the same step as the unit commit. Close #15 after the CTO accepts the cut.

| Unit | Issue | Status |
|------|-------|--------|
| U1 | [#15](https://github.com/cheslav-zhur/smart-city-os/issues/15) | pending |
| U2 | [#15](https://github.com/cheslav-zhur/smart-city-os/issues/15) | pending |
| U3 | [#15](https://github.com/cheslav-zhur/smart-city-os/issues/15) | pending |

### U1. Authorize the Go ingest edge (ADR + pointers)

- **Status:** pending
- **Goal:** Repo rules allow this first Go ingest service; readers see broker/GCP as later.
- **Requirements:** R7, R8. AE3. KTD5.
- **Dependencies:** none
- **Files:**
  - `docs/adr/0009-go-ingest-edge.md` (new)
  - `docs/adr/README.md`
  - `docs/stack.md` and/or `docs/scope/03-north-star.md` (short pointer)
- **Approach:**
  1. ADR 0009: Accept Go under `apps/ingest` as local Intake edge; pipe to Python API; explicitly out: broker, Redis, GCP, domain rules on the edge, console proxy rewrite.
  2. Link from ADR README; one-line stack/horizon note that this is a named cut, not north-star-as-bundle.
  3. No Go binary required in this unit.
- **Patterns to follow:** Existing ADR tone (`0003`, `0007`); English only.
- **Test scenarios:** none (docs). Manual: ADR readable; README table lists 0009 Accepted.
- **Verification:** Docs review; no code tests.
- **Execution note:** Can ship before toolchain ok.

### U2. Go pipe service and tests

- **Status:** pending
- **Goal:** `apps/ingest` forwards `POST /events` to `API_UPSTREAM` with stdlib only.
- **Requirements:** R1, R3, R4. F1, F2. AE2 (at forwarder level). KTD1, KTD2, KTD3, KTD4, KTD7.
- **Dependencies:** U1 for authorization narrative; **CTO ok** for Go toolchain before install/build in the environment.
- **Files:**
  - `apps/ingest/go.mod`
  - `apps/ingest/cmd/ingest/main.go`
  - `apps/ingest/internal/proxy/` (or equivalent)
  - `apps/ingest/internal/proxy/proxy_test.go` (httptest upstream)
  - `apps/ingest/Dockerfile` (multi-stage; may land here or U3)
- **Approach:**
  1. Prefer failing forwarder test (wrong path/body/status) then implement.
  2. Stdlib server: `POST /events` proxy; `GET /health`; other routes 404.
  3. No third-party modules. Pin Go 1.23.x when toolchain is approved.
- **Patterns to follow:** Keep handler small; mirror hop-by-hop stripping idea from `apps/web/token_proxy.py` without copying Cloud Run token logic.
- **Test scenarios:**
  - POST body and Content-Type reach fake upstream at `/events`; response status/body returned to client.
  - Upstream 200 vs 201 vs 4xx/5xx pass through.
  - GET `/health` → 200.
  - GET `/events` or unknown path → 404 (no forward).
  - Missing `API_UPSTREAM` fails fast at process start (or clear 502 — pick one in implementation and test it).
- **Verification:** `cd apps/ingest && go test ./...`
- **Execution note:** Do not `apt`/image-install Go until CTO ok.

### U3. Local demo/sim run path through ingest

- **Status:** pending
- **Goal:** Documented local demo/sim uses Go as external ingest URL; stop cleans up; API still testable on 8000.
- **Requirements:** R1, R2, R5, R6, R7. F1, F3. AE1, AE3. KTD3, KTD6.
- **Dependencies:** U2
- **Files:**
  - `Makefile`
  - `scripts/run-demo.sh`
  - `scripts/stop-demo.sh`
  - `docker-compose.yml` (optional `ingest` under `demo` profile)
  - `README.md`, `docs/dev.md`
  - `apps/ingest/Dockerfile` if not in U2
- **Approach:**
  1. Start ingest after api is healthy; export `CITY_API_URL=http://127.0.0.1:8080` for sim.
  2. `make sim` / live demo document the same external URL.
  3. Keep API on 8000 for `make test-api`.
  4. Docs: external ingest → Go; broker + GCP later.
- **Patterns to follow:** Existing `.local/demo/*.pid` pattern in `run-demo.sh` / `stop-demo.sh`.
- **Test scenarios:**
  - No automated Compose expectation (same class as prior demo units).
  - Manual check: demo/sim via Go opens a case; console Send/Dismiss still work (AE1).
  - Docs match AE3.
- **Verification:** Manual demo path; `make test-api` still green; `go test ./...` still green.
- **Execution note:** Optional Compose service must not become the only way to run daily Makefile flow.

---

## Verification Contract

- Go: `cd apps/ingest && go test ./...` (after toolchain available).
- API domain: `make test-api` (unchanged; may hit API directly).
- Docs: ADR 0009 + README/dev path describe Go as local external ingest; broker/GCP named as later.
- Manual: `make demo` (or documented equivalent) → console loop still works.
- Do not require CI LLM. Add CI `go test` when U2 lands if the workflow is the repo gate for new languages.

## Definition of Done

- U1–U3 done or explicitly deferred by the CTO.
- R1–R8 satisfied; AE1–AE3 checkable.
- No broker/Redis/GCP ingest/token_proxy rewrite in the diff.
- Abandoned experiment code removed.
- Plan unit statuses marked on unit commits; issues closed via `Closes #n` when present.
