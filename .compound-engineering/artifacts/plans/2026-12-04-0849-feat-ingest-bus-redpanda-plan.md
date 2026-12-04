---
title: Ingest bus Redpanda - Plan
type: feat
date: 2026-12-04
topic: ingest-bus-redpanda
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
origin: docs/scope/03-north-star.md
github_issue: 18
---

# Ingest bus Redpanda - Plan

## Goal Capsule

- **Objective:** On the local demo/sim path, traffic facts still reach the duty desk with the same HITL behavior, but they travel through a durable Redpanda bus between the Go ingest edge and the API.
- **Means:** Minimal insert bus (approach A): Go edge publishes (franz-go); `cmd` consumer in the same `apps/ingest` module delivers into existing `POST /events`; HTTP succeeds after publish ack; fail loud if the broker is down (KTD1–KTD8).
- **Authority:** `docs/scope/03-north-star.md` (Bus / Intake). Go edge shape stays under [ADR 0009](../../../docs/adr/0009-go-ingest-edge.md) and the go-edge plan; this cut adds ADR 0010 for the bus. Redis, stress sims, GCP ingest, schema registry, and replay acceptance are not active scope.
- **Execution profile:** Standard. Cut name **ingest-bus**. Units `ingest-bus-U1`…. One unit at a time; CTO names the next unit. Redpanda image and `go get` of franz-go wait for explicit CTO ok.
- **Stop if:** NATS/RabbitMQ replace Redpanda in this cut; edge local buffering; schema registry; replay as a required acceptance; fan-out second consumer as in-cut delivery; `jobs` replaced by the broker; `learning/` sandbox paths; HITL/drone rules change; rename/move of `apps/ingest` out of this cut.
- **Tail ownership:** Parent chat executes named units. Status lives in this file. Do not mark units done without a unit commit.
- **Open blockers:** None for planning. Before units that pull the Redpanda image or add franz-go: CTO ok (see Implementation constraints).

**Product Contract preservation:** Product Contract unchanged (stable R/A/F/AE IDs). Planning sections added below.

## Product Contract

### Summary

Put Redpanda between the existing Go ingest edge and the duty API on the local path. Demo/sim use only that path; the desk, Occupancy, and Postgres `jobs` stay as they are. Payload meaning matches today's `POST /events`. Docs and an ADR authorize this first bus cut and name deferred neighbors (replay, registry, Redis, GCP).

### Problem Frame

The Go edge is a synchronous HTTP pipe into the API. North-star Intake wants a bus so facts do not wait on the desk process and services do not share fate. The edge exists; the next Intake brick is the broker, without turning the first cut into a full platform (registry, many consumers, hosted ingest).

### Key Decisions

- **Redpanda** over NATS for this first bus. `(session-settled: user-directed — chosen over NATS: Kafka-path / city-log learning)` Governs R1.
- **Minimal insert bus (approach A)** over fan-out-in-cut or sim-direct-to-broker. `(session-settled: user-directed — chosen over approach B fan-out stub and over bypassing Go)` Governs R2, R3, R4.
- **Hard demo/sim cutover** through the bus. `(session-settled: user-directed — chosen over optional dual path)` Governs R5.
- **Duty API remains reachable for tests** and manual hits. `(session-settled: user-directed — chosen over broker-only external ingest)` Governs R6.
- **Fail loud** when the broker is unavailable at publish time. `(session-settled: user-approved — chosen over edge local buffer: keep edge a pipe)` Governs R7.
- **Success bar like go-edge** (demo through bus → same desk; ADR; docs; named path tests). `(session-settled: user-directed — chosen over requiring replay acceptance in this cut)` Governs R8, R9, AE1–AE3.
- **No schema registry** this cut — topic carries the same event meaning as HTTP ingest. `(session-settled: user-directed — chosen over registry-in-cut)` Governs R10.
- **Product tree, not learning folders.** `(session-settled: user-directed — chosen over labs/sandbox paths)` Governs R1, R2.

### How This Work Fits Together

<!-- ce-section: work-relationships -->

This plan owns the **local Redpanda insert bus** between Go edge and duty API only. The broader north-star practice path is the current understanding, not a committed roadmap.

- Go edge ingest — **Depends on** completed go-edge (`.compound-engineering/artifacts/plans/2026-12-03-0739-feat-go-edge-ingest-plan.md`); this cut extends that door.
- Topic replay / reread acceptance — **Depends on** this bus existing; **Enables** offset/consumer-group learning. Explicit next cut (user-directed deferral).
- Fan-out (second real consumer) — **Depends on** this bus; natural after or with replay; not in this plan.
- Schema registry — **Depends on** a stable topic contract; later.
- Redis hot counters / limits — **Can proceed independently of** this plan once a load story exists; natural after bus or stress harness.
- Stress with many sims — **Depends on** a stable ingest door including this bus; not in this plan.
- GCP hosted ingest through Go/broker — **Depends on** local edge + bus shape; later cut.
- Postgres `jobs` / worker — **Shares** the desk with this path but is not replaced by the bus.

### Actors

- A1. Simulator — posts traffic facts over HTTP to the Go edge on the documented local path.
- A2. Go ingest edge — accepts external event HTTP; publishes to Redpanda (no longer a silent direct-only pipe on the demo path).
- A3. Bus consumer — reads the topic and delivers into existing duty ingest semantics.
- A4. Duty API — persists events, Occupancy, enqueues jobs; remains source of idempotency and domain rules.
- A5. Duty operator — unchanged: list, card, Send/Dismiss.

### Key Flows

- F1. External event via bus
  - **Trigger:** Simulator posts an event to the Go edge on the demo/sim path.
  - **Actors:** A1, A2, A3, A4
  - **Steps:** Go accepts; publishes to Redpanda; consumer delivers to duty ingest; API persists and applies existing rules.
  - **Outcome:** Event in Postgres; case/job behavior matches today's ingest for the same payload meaning.
  - **Covered by:** R2, R3, R4, R5, R10
- F2. Duplicate event_id
  - **Trigger:** Same `event_id` arrives again through the bus path.
  - **Actors:** A2, A3, A4
  - **Steps:** Publish/consume as F1; API applies existing duplicate semantics.
  - **Outcome:** One event row; no double-open from the duplicate alone.
  - **Covered by:** R4
- F3. Broker down at publish
  - **Trigger:** Redpanda unavailable when Go would publish.
  - **Actors:** A1, A2
  - **Steps:** Publish fails; Go surfaces failure to the client; no silent local buffer on the edge.
  - **Outcome:** Caller sees failure; event is not pretended-accepted.
  - **Covered by:** R7
- F4. Operator shift unchanged
  - **Trigger:** A case opened from an event that arrived via the bus.
  - **Actors:** A5, A4
  - **Steps:** Console list/card; Send/Dismiss as today.
  - **Outcome:** No new operator steps for the bus.
  - **Covered by:** R8

```mermaid
flowchart LR
  sim[Simulator] --> goEdge[Go ingest edge]
  goEdge --> bus[Redpanda]
  bus --> consumer[Bus consumer]
  consumer --> api[Duty API]
  api --> db[(Postgres events/cases)]
```

### Requirements

**Bus presence**

- R1. A Redpanda-based message bus exists on the documented local demo/dev path for this cut (product path, not a learning/sandbox-only path).
- R2. On that path, the Go ingest edge publishes accepted external events to the bus rather than treating a direct HTTP hop to the duty API as the demo/sim delivery mechanism.

**Insert semantics**

- R3. A single consumer path delivers bus messages into existing duty ingest so event meaning matches today's `POST /events` payloads (no schema registry in this cut).
- R4. Idempotency on `event_id`, kind rules, and Occupancy remain the duty API's responsibility; results after the bus hop match direct API ingest for the same payload meaning.
- R5. Documented local demo and live sim send only through the bus path (hard cutover for those flows).
- R6. Direct duty API ingest remains available for automated tests and manual debugging.
- R7. If the bus is unavailable at publish time, the edge fails the client-visible request rather than accepting and buffering locally.

**Desk unchanged**

- R8. Duty operator flows (list, card, Send/Dismiss, drone stub rules) do not gain bus-specific steps or statuses.

**Documentation / authorization**

- R9. Docs and an ADR authorize this first Redpanda bus cut, update the go-edge “broker later” pointers, and name deferred neighbors (at least: replay acceptance, schema registry, Redis, GCP ingest, fan-out).
- R10. Topic payloads carry the same event meaning as current HTTP ingest; schema registry is out of this delivery.

### Acceptance Examples

- AE1. Local sim/demo through the bus still creates at most one open case for an opening sequence as today. Covers R2, R4, R5, R8.
- AE2. Duplicate `event_id` through the bus yields one stored event (API duplicate semantics). Covers R4.
- AE3. With Redpanda down, a publish attempt via Go fails visibly to the client (no silent accept). Covers R7.
- AE4. Pytest (or equivalent) can still exercise duty ingest without requiring the bus. Covers R6.

### Success Criteria

- Documented `make demo` / live sim path runs through Redpanda and leaves the console/HITL story unchanged.
- ADR + horizon/stack/dev pointers authorize the bus and list deferred cuts, including replay as the named next learning cut.
- Named tests cover the publish/consume path enough that planning can point at them without inventing acceptance.

### Scope Boundaries

**In**

- Local Redpanda on the demo/dev path.
- Go publish + one consumer into existing ingest semantics.
- Hard cutover of documented demo/sim.
- ADR and docs.

**Deferred for later**

- Topic replay / reread as acceptance (next cut after this bus).
- Fan-out second consumer.
- Schema registry.
- Edge local buffering / store-and-forward.
- Redis, stress-many-sims, GCP hosted ingest.
- Replacing Postgres `jobs` with the bus.

**Outside**

- NATS or RabbitMQ as this cut's broker.
- North-star-as-a-bundle (microservices split, map, Kubernetes).
- Learning/sandbox-only broker folders as the product path.
- Changing HITL / drone confirm rules.

### Dependencies / Assumptions

- Go ingest edge from ADR 0009 is present and is the external HTTP door.
- Claim check (session): no broker wiring in Compose/apps today; idempotency and Occupancy stay on the API; `jobs` remain the desk async path.

### Outstanding Questions

**Deferred to Planning** — resolved in Planning Contract (KTD1–KTD8). No product blockers remain.

### Sources / Research

- `docs/scope/03-north-star.md` — Bus; Intake row (NATS or Kafka, schema registry; Go pipe first).
- `docs/adr/0009-go-ingest-edge.md` — edge is pipe; broker not authorized there.
- `.compound-engineering/artifacts/plans/2026-12-03-0739-feat-go-edge-ingest-plan.md` — broker Depends on edge.
- Grounding dossier (machine-local): `/tmp/compound-engineering-1000/ce-brainstorm/ingest-bus-redpanda/grounding.md`.
- Parent index: GitHub issue #18.
- Sim today expects JSON with `case_id` on POST (`apps/sim/run.py`); bus publish-ack must update that expectation (KTD4).

---

## Planning Contract

### Key Technical Decisions

- KTD1. Keep the module at `apps/ingest`; add `cmd/consumer` (binary name `ingest-consumer`). Do not rename/move the folder in this cut. `(session-settled: user-directed — chosen over apps/bus-consumer and over renaming apps/ingest)` Instantiates R1, R2, R3.
- KTD2. Kafka client is **franz-go** (`github.com/twmb/franz-go`). `(session-settled: user-directed — chosen over segmentio/kafka-go and confluent-kafka-go)` Instantiates R1, R2, R3.
- KTD3. Local broker is **Redpanda** in Compose (demo/dev path). Single topic `city.traffic.events`; consumer group `city-duty-ingest`. Env: `KAFKA_BROKERS` (required for publish/consume), `KAFKA_TOPIC` (default topic name above), `API_UPSTREAM` on the consumer (POST `/events`). Instantiates R1, R5.
- KTD4. HTTP success means **publish ack**, not desk persistence. Edge returns **202** with a small JSON ack (include `event_id`; no `case_id`). Update sim tape/live so success does not require `case_id` on POST; tape verifies the case via a short poll of the duty API (or documented wait) after the bus path. `(session-settled: user-approved — chosen over sync end-to-end through the bus)` Instantiates R2, R5, R7, AE1.
- KTD5. Consumer POSTs the raw topic value as the event JSON body to `{API_UPSTREAM}/events` (same meaning as today's ingest). On API success, commit offsets; on retryable failure, do not commit (at-least-once; API idempotency on `event_id` covers duplicates). Instantiates R3, R4, R10.
- KTD6. Authorization: ADR **0010** — first local Redpanda bus between Go edge and API; does not unlock microservices bundle, registry, or replay acceptance. Update ADR 0009/stack/dev/README “broker later” pointers to point at this cut / next deferred neighbors. Instantiates R9.
- KTD7. Demo/Makefile: start Redpanda → api → ingest (publisher) → ingest-consumer → web/worker; wait on broker + ingest health before live sim. `scripts/dev_status.py` gains Redpanda (and consumer) rows. Instantiates R5, R1.
- KTD8. Tests: producer/consumer unit tests with fakes/mocks (no required live broker in `go test` default); optional Compose smoke left manual like go-edge demo. Domain pytest stays on API directly (R6 / AE4).

### Technical Design (directional)

```text
sim --CITY_API_URL--> :8080 cmd/ingest (publish)
                         |
                         v
                   Redpanda topic city.traffic.events
                         |
                         v
              cmd/consumer --> :8000 POST /events --> Postgres
```

- Replace the edge's silent HTTP forward on the demo path with: read body → produce to topic → wait for produce ack → 202 JSON ack; broker errors → fail loud (5xx/502).
- `GET /health` on ingest stays; consumer may expose a trivial `/health` or be pid/tcp-only on the status board.
- Do not parse domain rules in Go; bytes through the bus match HTTP ingest JSON.

### System-Wide Impact

- New dependency: franz-go (after CTO ok); Redpanda container on the demo path.
- Demo process set grows: redpanda + ingest-consumer.
- Sim POST semantics change (no immediate `case_id`) — document in `docs/dev.md`.
- ADR 0003/0009 remain; 0010 extends Intake with the bus.

### Risks and Dependencies

- Forgetting sim `case_id` adaptation breaks `make sim` tape even when the bus works — cover in U3/U5 (KTD4).
- Pulling Redpanda / `go get` without CTO ok violates install rules — gate those units.
- At-least-once + slow consumer: duplicates hit API idempotency; still one event row (AE2).
- Dual mental model (202 from edge vs Event JSON from API) confuses operators of the sim — docs must show both URLs and the ack shape.

### Assumptions

- Event JSON fields stay as today (`event_id`, `segment`, `speed`, `kind`, `recorded_at`).
- No Python Kafka client in this cut.
- Parent issue [#18](https://github.com/cheslav-zhur/smart-city-os/issues/18); unit issues only when CTO names a unit.

### Implementation constraints

- Cut name: **ingest-bus**. Plan-local ids `U1`–`U5`. Commits: `feat(…): ingest-bus-U…`.
- One unit at a time. Talk at the unit boundary before writing it.
- Before starting a unit: if that unit has no GitHub issue, say so and wait. Do not open issues unasked.
- Do not `go get` franz-go, pull Redpanda images, or apt-install broker tools until the CTO says ok / go ahead.
- Do not add schema registry, replay harness, second consumer, Redis, or NATS.
- Existing API pytest remains the domain contract; do not require all ingest tests to route through the bus.

### Sequencing

U1 authorize (ADR/docs) → U2 Redpanda Compose/env (needs image ok) → U3 Go publish + sim ack adaptation (needs franz-go ok) → U4 consumer → U5 demo/status/docs hard cutover. U1 can land before any install.

### Sources and Research

- Edge pipe: `apps/ingest/internal/proxy/proxy.go`.
- Sim `case_id`: `apps/sim/run.py` `post_samples` / `run_tape`.
- Demo: `scripts/run-demo.sh`, `Makefile`, `scripts/dev_status.py` `SERVICES`.
- Next free ADR id: **0010** (`docs/adr/README.md`).
- franz-go: https://github.com/twmb/franz-go

---

## Implementation Units

GitHub issues are an index. Status stays in this file. Cut name: **ingest-bus**.

Parent cut: [#18](https://github.com/cheslav-zhur/smart-city-os/issues/18). Open a unit issue only when the CTO names that unit. Unit commits may reference `#18`; use `Closes #n` only for a dedicated unit issue. Mark **Status** here in the same step as the unit commit. Close #18 after the CTO accepts the cut.

| Unit | Issue | Status |
|------|-------|--------|
| U1 | [#18](https://github.com/cheslav-zhur/smart-city-os/issues/18) | pending |
| U2 | [#18](https://github.com/cheslav-zhur/smart-city-os/issues/18) | pending |
| U3 | [#18](https://github.com/cheslav-zhur/smart-city-os/issues/18) | pending |
| U4 | [#18](https://github.com/cheslav-zhur/smart-city-os/issues/18) | pending |
| U5 | [#18](https://github.com/cheslav-zhur/smart-city-os/issues/18) | pending |

### U1. Authorize the Redpanda bus (ADR + pointers)

- **Status:** pending
- **Goal:** Repo rules allow this first local Redpanda bus; readers see replay/registry/GCP as later.
- **Requirements:** R9. KTD6.
- **Dependencies:** none
- **Files:**
  - `docs/adr/0010-redpanda-ingest-bus.md` (new)
  - `docs/adr/README.md`
  - `docs/stack.md`, `docs/scope/03-north-star.md` (short pointer)
  - `docs/adr/0009-go-ingest-edge.md` and/or README/dev one-liners: broker no longer “unplanned later” only — point at 0010 without reversing 0009’s edge decision
- **Approach:**
  1. ADR 0010: Accept Redpanda between Go edge and API on the local path; publish-ack; one Go consumer; out: registry, replay acceptance, fan-out, edge buffer, NATS/RabbitMQ.
  2. Link from ADR README; horizon/stack note that this is a named cut, not north-star-as-bundle.
  3. No broker binary required in this unit.
- **Patterns to follow:** ADR 0009 tone; English only.
- **Test scenarios:** none (docs). Manual: ADR readable; README table lists 0010 Accepted.
- **Verification:** Docs review; no code tests.
- **Execution note:** Can ship before image/client ok.

### U2. Redpanda on the local Compose/dev path

- **Status:** pending
- **Goal:** Documented local path can run a Redpanda broker and the agreed topic exists for demo wiring.
- **Requirements:** R1. KTD3, KTD7 (broker half).
- **Dependencies:** U1; **CTO ok** before pulling Redpanda images.
- **Files:**
  - `docker-compose.yml` (redpanda service; demo profile or always-on local as planning chooses consistently with postgres)
  - Env samples / `docs/dev.md` broker URL notes (full demo cutover still U5)
- **Approach:**
  1. Add Redpanda with Kafka-compatible listener reachable from host and from ingest containers.
  2. Bootstrap topic `city.traffic.events` (entrypoint script, `rpk`, or first-producer auto-create if explicitly documented — prefer explicit create for demo reliability).
  3. Do not wire hard demo cutover until U5.
- **Patterns to follow:** Existing Compose service style; pin an image tag.
- **Test scenarios:**
  - Manual: broker accepts Kafka protocol on the documented port after `compose up`.
  - Topic present or creatable as documented.
- **Verification:** Manual Compose up; no product pytest required.
- **Execution note:** Do not pull images until CTO ok.

### U3. Go edge publishes (franz-go) + sim ack adaptation

- **Status:** pending
- **Goal:** Demo-path edge accepts HTTP, publishes to the topic, returns 202 ack; fails loud if broker down; sim no longer requires `case_id` on POST.
- **Requirements:** R2, R7, R10. F1 (publish half), F3. AE3. KTD2, KTD4.
- **Dependencies:** U2 for a real broker when integration-checking; **CTO ok** for `go get` franz-go before adding the module.
- **Files:**
  - `apps/ingest/go.mod` / `go.sum`
  - `apps/ingest/cmd/ingest/` and `internal/` (publish path replacing silent forward on bus-enabled config)
  - `apps/ingest/...` producer tests (fake broker or interface)
  - `apps/sim/run.py` (+ tests) for ack / poll behavior
- **Approach:**
  1. Prefer failing producer test, then implement publish + 202 ack JSON.
  2. Config: require `KAFKA_BROKERS` when running in bus mode; keep fail-fast on misconfig.
  3. Adapt sim: treat 2xx without `case_id` as publish success; tape polls API for an open case (bounded wait) instead of reading `case_id` from POST.
- **Patterns to follow:** Keep handlers small; no domain validation in Go (ADR 0009).
- **Test scenarios:**
  - Produce path sends payload bytes to the topic; 202 returned after ack.
  - Broker unavailable → non-2xx to client (AE3).
  - Sim tape still ends with an opened case when consumer+API are up (full path may wait for U4/U5 manual); unit-level sim test: missing `case_id` on 202 does not crash; poll helper behaves.
- **Verification:** `cd apps/ingest && go test ./...`; sim unit tests as touched.
- **Execution note:** Do not add franz-go until CTO ok.

### U4. Go `ingest-consumer` delivers to duty API

- **Status:** pending
- **Goal:** Consumer reads the topic and POSTs into existing `POST /events`; offsets follow API success; duplicates safe via API idempotency.
- **Requirements:** R3, R4, R10. F1, F2. AE2. KTD1, KTD5.
- **Dependencies:** U3
- **Files:**
  - `apps/ingest/cmd/consumer/` (or `cmd/ingest-consumer/`)
  - `apps/ingest/internal/` consume + HTTP deliver helpers
  - Consumer tests with fake fetcher / fake API
- **Approach:**
  1. Consumer group `city-duty-ingest`; POST body = record value; Content-Type JSON.
  2. Commit only after successful API response; retry/transient errors keep the message.
  3. Makefile target to run the consumer locally (full demo glue in U5).
- **Patterns to follow:** Same module as edge; stdlib HTTP client to API.
- **Test scenarios:**
  - Record value POSTed to `/events`; 2xx → offset commit signaled.
  - API 5xx → no commit / retry path exercised in test double.
  - Duplicate `event_id` delivery still one stored event when hitting real API semantics (may be API pytest + documented bus note; or consumer integration manual).
- **Verification:** `go test ./...`; `make test-api` still green.
- **Execution note:** Feature-bearing; named tests required.

### U5. Demo/status hard cutover through the bus

- **Status:** pending
- **Goal:** Documented `make demo` / live sim use Redpanda end-to-end; status board shows broker (+ consumer); docs match R9 deferred list including replay next.
- **Requirements:** R1, R5, R6, R8, R9. F1, F4. AE1, AE4. KTD7.
- **Dependencies:** U2, U3, U4
- **Files:**
  - `Makefile`, `scripts/run-demo.sh`, `scripts/stop-demo.sh`
  - `scripts/dev_status.py`
  - `README.md`, `docs/dev.md`, `docs/stack.md` as needed
  - Compose ingest service env for brokers; consumer service under demo profile
- **Approach:**
  1. Start order: postgres/api → redpanda → ingest → ingest-consumer → web/worker → sim with `CITY_API_URL` still `:8080`.
  2. Wait scripts: Redpanda ready + ingest `/health` (+ consumer health if exposed).
  3. Docs: external path through bus; API `:8000` for pytest; deferred replay/registry/Redis/GCP/fan-out.
- **Patterns to follow:** Existing `.local/demo/*.pid` pattern; status `SERVICES` list.
- **Test scenarios:**
  - Manual AE1: demo/sim through bus opens at most one case; Send/Dismiss still work.
  - Manual AE3 optional if not covered in U3 alone.
  - `make test-api` without broker still green (AE4).
- **Verification:** Manual demo path; `go test ./...`; `make test-api`.
- **Execution note:** Optional Compose must not become the only daily Makefile flow if Makefile path remains primary (same as go-edge).

---

## Verification Contract

- Go: `cd apps/ingest && go test ./...` (after franz-go present).
- API domain: `make test-api` (direct API; bus not required).
- Sim: unit tests touched in U3; manual demo for AE1.
- Docs: ADR 0010 + README/dev/stack pointers.

## Definition of Done

- All units U1–U5 marked done in this file with matching commits (`ingest-bus-U…`).
- AE1–AE4 satisfiable on the documented local path.
- Parent [#18](https://github.com/cheslav-zhur/smart-city-os/issues/18) closable after CTO accepts the cut.
- No schema registry, replay acceptance harness, or second consumer shipped in this cut.
