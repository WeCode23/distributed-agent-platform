# Distributed Agent Execution Platform

**Last updated:** 2026-12-07

The Distributed Agent Execution Platform (DAEP) is an in-progress foundation for reliable, observable execution of agent workflows across workers. The repository includes the initial PostgreSQL schema, data-model documentation, local PostgreSQL and RabbitMQ infrastructure, a Python/FastAPI application foundation, workflow schemas, and a thin workflow-submission API. Database-backed workflow acceptance, orchestration, and workers remain under development.

## Current scope

- PostgreSQL schema for workflow requests and steps, execution attempts, tool invocations, an event outbox, immutable workflow checkpoints, and artifact metadata.
- Constraints and indexes for workflow ordering, retry history, checkpoint versioning, and common execution queries.
- Local PostgreSQL and RabbitMQ services managed with Docker Compose.
- Python 3.12 application configured with `uv`, FastAPI, Pydantic, and asynchronous SQLAlchemy connectivity.
- `POST /api/v1/workflows` request validation and HTTP 202 response contract; workflow persistence and outbox publication are not implemented yet.

## Architecture direction

The platform is intended to keep these responsibilities separate:

1. **Agent runtime** — agent lifecycle, context, capabilities, and policies.
2. **Workflow orchestration** — workflow definition and execution; the orchestrator is one part of the platform, not the entire platform.
3. **Execution infrastructure** — queues, workers, persistence, leases, and crash recovery.
4. **Model gateway** — model selection, rate limits, token budgets, and retries.
5. **Governance and observability** — approvals, guardrails, audit trails, traces, and metrics.

RabbitMQ is the initial broker choice for reliable task distribution. Kafka can be considered later if throughput or event-streaming requirements call for it.

| Area | Current status / direction |
| --- | --- |
| Database | PostgreSQL 17; schema in `migrations/001_initial_schema.sql` |
| Message broker | RabbitMQ 4 with management UI for local development |
| API and application language | Python 3.12 and FastAPI; initial API and schema foundation implemented |
| Workflow orchestration | LangGraph is a planned option |
| Cache, vector search, telemetry, dashboards | Redis, Qdrant, OpenTelemetry, Prometheus, and Grafana are future options, not currently configured |
| Deployment | Docker Compose for local dependencies; Kubernetes is a future direction |

## Repository layout

```text
daep_platform/config.py              Centralized application settings
daep_platform/persistence/           Async SQLAlchemy database and ORM models
daep_platform/schemas/workflow.py    Workflow submission and response schemas
services/api/                        FastAPI application and workflow route
services/workflow_service.py         Workflow acceptance service (persistence pending)
services/idempotency.py              Canonical request fingerprint helper
migrations/                          Initial schema and fingerprint migration
deploy/docker-compose.yml            Local PostgreSQL and RabbitMQ services
tests/                               Unit and integration test suites
```

## Prerequisites

- Docker Engine with the Docker Compose plugin
- `psql` (optional, if you want to inspect or query the database from your host)

## Run locally

Start PostgreSQL and RabbitMQ:

```bash
docker compose -f deploy/docker-compose.yml up -d
```

Apply the initial schema to the empty local database:

```bash
docker compose -f deploy/docker-compose.yml exec -T postgres \
	psql -U daep -d daep < migrations/001_initial_schema.sql
```

The schema migration is an initial, one-time migration and is not idempotent. Apply it only to a new/empty database; use versioned follow-up migrations for later schema changes.

Local service endpoints:

| Service | Address | Local development credentials |
| --- | --- | --- |
| PostgreSQL | `localhost:5432` (database `daep`) | user `daep`, password `daep_local_dev` |
| RabbitMQ AMQP | `amqp://localhost:5672` | user `daep`, password `daep_local_dev` |
| RabbitMQ management UI | <http://localhost:15672> | user `daep`, password `daep_local_dev` |

The credentials in `deploy/docker-compose.yml` are for local development only. Do not reuse them outside a local environment or expose these ports publicly.

Stop the services while retaining their data volumes:

```bash
docker compose -f deploy/docker-compose.yml down
```

To also delete the local database and broker data, use `docker compose -f deploy/docker-compose.yml down -v`. This permanently removes the named volumes.

## Data model

The schema includes:

- `workflow_requests` and `workflow_steps` for submitted workflows and ordered steps.
- `execution_attempts` for individually numbered retries, unique per step.
- `tool_executions` for idempotent tool invocations and execution timing.
- `outbox_events` for publication status and expiring publisher claims.
- `workflow_checkpoints` for immutable, uniquely versioned recovery snapshots.
- `artifacts` for object-storage references, content types, checksums, and sizes.

See [`docs/architecture/data_model.md`](docs/architecture/data_model.md) for the documented columns and constraints. The SQL migration is the executable schema definition.

## Day 1–2 progress — 2026-12-03

**Completed:**

- Defined the initial platform boundaries and technology direction.
- Documented the workflow data model, including retries, tool timing, outbox claims, immutable checkpoints, and artifact content types.
- Created the initial PostgreSQL schema, constraints, and query indexes.
- Added a Docker Compose setup for local PostgreSQL and RabbitMQ.
- Applied the initial migration successfully and validated the Compose configuration.
- Added local setup, migration, and service-access instructions to this README.

**Still planned for Days 1–2:**

- Capture functional requirements and non-functional requirements (NFRs).
- Add an architecture diagram and initial architecture decision records (ADRs).
- Implement the FastAPI application foundation.

The architecture-and-foundation phase was in progress at this point; items above were not considered complete until their artifacts or implementation were added.

## Day 2 progress — 2026-12-04

**Work completed today:**

- Set up the Python 3.12 development environment and project configuration with `uv`.
- Added centralized settings and asynchronous SQLAlchemy database connectivity; verified PostgreSQL connectivity.
- Added seven SQLAlchemy ORM models for workflows, steps, execution attempts, tool executions, outbox events, checkpoints, and artifacts.
- Added Pydantic workflow request and response schemas. `input_payload` accepts any JSON value, and unexpected request fields are rejected.
- Built the FastAPI application with a health route and `POST /api/v1/workflows` returning HTTP 202 with a generated workflow UUID and `accepted` status.
- Added idempotency-key request handling at the route boundary and a canonical SHA-256 request fingerprint helper. Added migration `002_add_request_fingerprint.sql` and aligned the ORM model.
- Added unit and API tests covering schema validation, JSON payload variants, request fingerprints, endpoint responses, and required idempotency headers.
- Ran the test suite successfully and resolved lint and dependency-injection issues encountered during development.

**Still in progress:**

- Persist accepted workflows and initial workflow state in PostgreSQL.
- Enforce idempotency by returning existing workflows for matching retries and rejecting key reuse with a different request.
- Insert the workflow and outbox event atomically in one transaction.
- Add database-backed integration tests for creation, retries, conflicts, outbox insertion, and rollback.
- Publish outbox events to RabbitMQ through a separate publisher; the API does not publish directly to the broker.

The API currently establishes the HTTP contract and service boundary only. It does not yet persist requests, enforce idempotency, or create outbox events.

## Day 3 progress — 2026-12-07

**Work completed today:**

- Implemented database-backed workflow submission in `services/workflow_service.py`.
- Added SHA-256 request fingerprint generation for detecting reuse of an idempotency key with different request content.
- Added PostgreSQL conflict handling for `workflow_requests.idempotency_key`:
  - A matching retry returns the existing workflow ID.
  - Reuse of the key with a different workflow type or input payload returns HTTP 409 Conflict.
- Added transactional creation of the workflow record and its initial `workflow.submitted` outbox event in the same database transaction.
- The workflow and outbox event are committed together, preventing an orphaned event or workflow when transaction processing fails.
- Added database-backed FastAPI integration tests for creation, duplicate retries, conflicting request payloads, validation, and missing idempotency headers.
- Added an async PostgreSQL test-session fixture and dependency override for integration testing.
- Updated the architecture diagram and split the Day 2 documentation into separate handover sections.

**Still planned:**

- Add database-backed tests for outbox insertion, rollback, and transaction failure behavior.
- Implement the outbox publisher and RabbitMQ publication confirmation flow.
- Add workflow steps and distributed worker execution with leases and fencing tokens.
- Add checkpoint recovery, tool idempotency enforcement, artifact storage, orchestration, and observability.

## Project status

The repository now includes a runnable FastAPI foundation and automated tests, but it is not yet an operational workflow platform: submission persistence, transactional outbox processing, workflow orchestration, workers, and production deployment configuration are still pending.

The HTTP contract and database-backed submission service are implemented. Outbox publication and worker execution remain separate future stages.

