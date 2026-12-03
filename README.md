# Distributed Agent Execution Platform

**Last updated:** 2026-12-03

The Distributed Agent Execution Platform (DAEP) is an in-progress foundation for reliable, observable execution of agent workflows across workers. The repository currently contains the initial PostgreSQL schema, its data-model documentation, and a Docker Compose environment for local PostgreSQL and RabbitMQ. The API, orchestrator, workers, and other runtime components are design targets and are not implemented yet.

## Current scope

- PostgreSQL schema for workflow requests and steps, execution attempts, tool invocations, an event outbox, immutable workflow checkpoints, and artifact metadata.
- Constraints and indexes for workflow ordering, retry history, checkpoint versioning, and common execution queries.
- Local PostgreSQL and RabbitMQ services managed with Docker Compose.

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
| API and application language | FastAPI and Python are planned; no API/runtime package is included yet |
| Workflow orchestration | LangGraph is a planned option |
| Cache, vector search, telemetry, dashboards | Redis, Qdrant, OpenTelemetry, Prometheus, and Grafana are future options, not currently configured |
| Deployment | Docker Compose for local dependencies; Kubernetes is a future direction |

## Repository layout

```text
deploy/docker-compose.yml            Local PostgreSQL and RabbitMQ services
migrations/001_initial_schema.sql    Initial PostgreSQL schema and indexes
docs/architecture/data_model.md      Tables, columns, and domain constraints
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

**Completed today:**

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

The architecture-and-foundation phase is in progress; the items above are not represented as complete until their artifacts or implementation are added.

## Project status

This repository is currently a schema and local-infrastructure foundation. It does not yet include a runnable HTTP API, worker process, workflow submission example, automated test suite, or production deployment configuration. Those components should be added before treating DAEP as an operational platform.

