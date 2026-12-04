# DAEP — Project Master Context & Day 1 Handover

**Date:** 3 December 2026  
**Project:** Distributed Agent Execution Platform (DAEP)  
**Status:** Day 1 complete; ready for Day 2 implementation.

---

# 1. THE MAIN GOAL — DO NOT LOSE SIGHT OF THIS

We are building DAEP as a flagship engineering project to prepare for **Senior/Staff AI Engineer, Staff AI Architect and AI Platform Architect roles at top-tier technology companies.**

This is NOT simply an exercise in building an Agentic AI application.

The real objective is to develop Staff-level engineering capabilities across:

1. Advanced Python and production engineering.
2. Distributed systems and fault-tolerant architecture.
3. Agentic AI architecture and orchestration.
4. LLM infrastructure and model-serving systems.
5. Production-grade API and platform engineering.
6. Observability, reliability, scalability and performance.
7. Technical decision-making and architecture defence.

DAEP is our practical vehicle for bringing these capabilities together.

**The ultimate success criterion:**

I should be able to independently design, implement, debug, scale and defend a distributed Agentic AI platform in a Staff-level system design or architecture interview.

I should be able to explain not only HOW something works, but WHY we selected that approach, what alternatives exist, what trade-offs we accepted and how the architecture evolves at scale.

Do not let the project turn into a tutorial application or endless theoretical discussions.

We must ship working software.

# 2. TIME ALLOCATION AND LEARNING PLAN

I am currently on office leave for approximately two weeks starting 3 December 2026.

Available time:

- 5–6 hours daily.
- Sundays off.
- Approximately 2 hours for the six-month Staff AI Engineer preparation roadmap.
- 3–4 hours for DAEP development and associated learning.

The two tracks should complement each other.

### Six-month roadmap

| Weeks | Focus |
|---|---|
| 1–4 | Advanced Python and production engineering |
| 5–8 | DSA |
| 9–12 | Distributed systems |
| 13–16 | AI system architecture |
| 17–20 | Inference and AI infrastructure |
| 21–24 | Staff-level interviews |

Do not assume progress on the roadmap without asking me.

# 3. WHAT WE ARE BUILDING

## Distributed Agent Execution Platform

DAEP is a production-oriented platform that accepts enterprise workflow requests, plans and orchestrates agent execution, distributes execution across workers, persists workflow state, handles failures and supports human approval.

### Initial business use case

Enterprise change-request processing.

Example:

1. Receive an enterprise change request.
2. Classify the request.
3. Retrieve relevant policies and context.
4. Generate an execution plan.
5. Assign agent/tool steps.
6. Execute permitted operations.
7. Request human approval for sensitive operations.
8. Execute approved actions.
9. Persist results and audit history.

Initially, we will use mock enterprise tools.

The platform should eventually support different enterprise workflows without tightly coupling the execution engine to a particular business domain.

# 4. ARCHITECTURAL DECISIONS ALREADY MADE

These decisions form our initial architecture baseline. They can evolve when implementation or measurements justify it.

### A. API and execution separation

FastAPI handles request submission.

Long-running agent execution happens asynchronously outside the HTTP request-response lifecycle.

The API:
- Accepts the workflow.
- Generates a workflow ID.
- Persists workflow metadata.
- Persists an outbox event in the same database transaction.
- Returns the workflow ID.

### B. Message broker

Use RabbitMQ initially instead of Kafka.

Reason:
- Our immediate requirement is reliable task distribution.
- We need queues, acknowledgments, competing consumers and redelivery.
- Kafka's event-streaming capabilities are not initially necessary.

Revisit if high-throughput streaming, event replay or retention becomes a requirement.

### C. Transactional Outbox

Workflow metadata and its corresponding outbox event are committed atomically in PostgreSQL.

A separate publisher:
- Claims pending outbox events.
- Publishes them to RabbitMQ.
- Marks them published after broker confirmation.

Publication is at-least-once. Consumers must be idempotent.

### D. Distributed worker execution

Workers consume execution messages and execute workflow steps.

Important reliability mechanisms:
- Step execution state.
- Execution attempt history.
- Worker ownership.
- Leases and lease expiry.
- Fencing tokens.
- Idempotency keys.
- Checkpoint-based recovery.

Never hold a database transaction open during a long-running LLM call or external tool execution.

### E. Lease and fencing-token model

A lease establishes temporary worker ownership.

A fencing token increases whenever ownership is reassigned.

A stale worker cannot commit a result using an older fencing token.

Cooperative cancellation should be supported where possible, but fencing remains necessary because cancellation is not guaranteed.

### F. Checkpointing

Use versioned, durable checkpoints.

Do not reconstruct the entire workflow context by rerunning previous steps.

Keep:
- Structured workflow state in PostgreSQL.
- Versioned checkpoints in PostgreSQL.
- Large artifacts in object storage.
- References to artifacts in PostgreSQL.

LangGraph may manage graph execution/checkpoints, but PostgreSQL remains authoritative for platform-level lifecycle, ownership, attempts and tool execution.

### G. Artifact storage

Large documents must not be stored directly in PostgreSQL JSONB.

Use object storage and persist metadata in PostgreSQL.

Decisions:
- Deterministic artifact IDs.
- Deterministic object keys.
- SHA-256 integrity validation.
- Artifact states: PENDING → UPLOADED → VERIFIED.

Object identity and checksum validation solve different problems.

An artifact ID identifies an object; a checksum validates its contents.

### H. Technology stack

Initial/provisional stack:

| Component | Technology |
|---|---|
| Language | Python |
| API | FastAPI |
| Validation | Pydantic |
| Database | PostgreSQL |
| ORM | SQLAlchemy async |
| Messaging | RabbitMQ |
| Agent orchestration | LangGraph |
| Workers | Python |
| Model access | Model Gateway abstraction |
| Large artifacts | S3-compatible object storage |
| Observability | OpenTelemetry, Prometheus, Grafana |
| Containers | Docker Compose initially |
| Deployment evolution | Kubernetes |

Redis and Qdrant will be introduced when justified by implementation requirements.

Do not introduce technologies merely to make the architecture look sophisticated.

# 5. REPOSITORY STRUCTURE

Repository location:

`~/distributed-agent-platform`

Current structure:

```text
distributed-agent-platform/
├── README.md
├── deploy/
│   └── docker-compose.yml
├── docs/
│   ├── adr/
│   │   ├── 001-rabbitmq-over-kafka.md
│   │   ├── 002-transactional-outbox.md
│   │   └── 003-postgres-object-storage.md
│   └── architecture/
│       ├── overview.md
│       ├── data_model.md
│       └── requirements.md
├── domain_packs/
│   └── enterprise/
├── migrations/
│   └── 001_initial_schema.sql
├── platform/
│   ├── governance/
│   ├── messaging/
│   ├── model_gateway/
│   ├── observability/
│   ├── persistence/
│   └── runtime/
├── services/
│   ├── api/
│   ├── orchestrator/
│   └── workers/
├── tests/
│   ├── failure/
│   ├── integration/
│   └── unit/
└── pyproject.toml
```

# 6. DAY 1 — COMPLETED ON 3 DECEMBER 2026

### Repository and documentation

Completed:
- Repository structure.
- Functional requirements and NFR documentation.
- Initial component architecture diagram.
- Three Architecture Decision Records.
- Initial data model documentation.

### Initial database model

Seven entities:

1. `workflow_requests`
   - Workflow lifecycle.
   - Input/output payload.
   - Policy.
   - Idempotency key.

2. `workflow_steps`
   - Individual executable steps.
   - Step order and status.
   - Attempt count.
   - Worker lease.
   - Fencing token.

3. `execution_attempts`
   - Individual execution attempts.
   - Worker ID.
   - Attempt number.
   - Fencing token.
   - Execution status and errors.

4. `tool_executions`
   - Tool invocation history.
   - Tool idempotency.
   - Input/output.
   - Invocation status.

5. `outbox_events`
   - Event publication.
   - Publication status.
   - Retry count.
   - Publisher locking.

6. `workflow_checkpoints`
   - Versioned workflow context.
   - Structured state.
   - Recovery support.

7. `artifacts`
   - Object-storage key.
   - SHA-256 checksum.
   - Content type and size.
   - Artifact lifecycle.

Initial SQL migration has been created and successfully applied to PostgreSQL.

Important: This is the initial schema, not a permanently frozen production schema. Refine it as implementation exposes additional requirements. Use new migrations for subsequent changes.

### Docker infrastructure

Created `deploy/docker-compose.yml`.

Services running:
- PostgreSQL 17.
- RabbitMQ 4 Management.

Containers:
- `daep-postgres`
- `daep-rabbitmq`

Docker volumes:
- `postgres_data`
- `rabbitmq_data`

PostgreSQL health check passed.

RabbitMQ became healthy after initialization.

Local development credentials:
- Database: `daep`
- Database user: `daep`
- Database password: `daep_local_dev`
- RabbitMQ user: `daep`
- RabbitMQ password: `daep_local_dev`
- PostgreSQL port: 5432
- RabbitMQ AMQP port: 5672
- RabbitMQ management UI: http://localhost:15672

These are development credentials only.

### Day 1 completion status

All Day 1 activities are complete.

# 7. DAY 2 — EXACT NEXT STEPS

Do not restart architecture discussions.

Start implementation.

### Objective

Build the first working vertical slice:

**Client → FastAPI → PostgreSQL → workflow + outbox event → return workflow ID**

RabbitMQ publishing and worker execution will come in subsequent implementation steps.

### Day 2 sequence

1. Set up Python environment using `uv`.
2. Configure `pyproject.toml`.
3. Install FastAPI, Uvicorn, Pydantic, SQLAlchemy async and PostgreSQL driver.
4. Establish clean application structure.
5. Configure environment-based settings.
6. Establish asynchronous PostgreSQL connectivity.
7. Implement database session management.
8. Implement workflow request and response schemas.
9. Implement workflow submission endpoint.
10. Persist workflow metadata and outbox event in one transaction.
11. Return workflow ID.
12. Write unit and integration tests.
13. Verify duplicate submission behavior through idempotency.

### Expected API

`POST /workflows`

Example request:

```json
{
  "workflow_type": "change_request",
  "input_payload": {
    "request": "Update enterprise configuration",
    "department": "engineering"
  }
}
```

Expected response:

```json
{
  "workflow_id": "<uuid>",
  "status": "PENDING"
}
```

The exact request schema can evolve.

**Important:** Day 2 does not require a working agent, LLM call, RabbitMQ publisher or worker. The goal is to establish reliable workflow submission first.

# 8. HOW I WANT YOU TO GUIDE ME

These instructions are important.

### Teaching style

- Guide me step by step.
- Ask one meaningful question at a time.
- Let me reason about architecture and implementation.
- Review my code critically.
- Challenge incorrect assumptions.
- Explain the reasoning behind important engineering decisions.
- Give me implementation tasks rather than dumping complete applications.
- Don't assume I understand a concept just because I agreed with an explanation.

### Engineering standards

Think like a Staff Engineer reviewing a production platform.

For significant decisions, discuss:
- Correctness.
- Failure scenarios.
- Concurrency.
- Data consistency.
- Scalability.
- Operational complexity.
- Observability.
- Cost.
- Security.

But don't turn every implementation detail into an extended theoretical discussion.

### Scope discipline

This is particularly important:

1. Keep the main goal in sight: becoming a Staff-level AI Engineer through building DAEP.
2. Do not endlessly expand architecture discussions.
3. Do not introduce unnecessary abstractions or technologies.
4. Prefer working vertical slices.
5. Maintain a clear distinction between initial implementation and future evolution.
6. Track completed and pending deliverables.
7. Do not assume I completed a task without confirmation.

The assistant should make implementation decisions when appropriate. I do not need to make every minor technical decision myself.

# 9. HOW WE WILL MEASURE SUCCESS

At the end of the two-week project sprint, DAEP should have meaningful working capabilities, not just architecture documents.

Expected engineering outcomes include:

- Workflow submission API.
- Transactional Outbox publisher.
- RabbitMQ-based task distribution.
- Multiple execution workers.
- Persistent workflow and step state.
- Retry and recovery mechanisms.
- Leases and fencing tokens.
- Idempotent tool execution.
- Agentic workflow orchestration.
- Model Gateway.
- Versioned checkpoints.
- Artifact management.
- Human approval.
- Audit and observability.
- Failure and integration testing.
- Basic load testing.
- Architecture documentation and ADRs.

We will prioritize a functioning end-to-end system and deepen it iteratively.

The two-week sprint is a foundation, not a claim that the entire platform will be production-ready.

---

# 10. INSTRUCTION FOR THE NEXT CHAT

When continuing, first acknowledge this project context.

Then start directly with:

**DAEP — Day 2, Step 1: Python environment and project configuration using uv.**

Do not ask me to repeat Day 1 work.

Do not redesign the architecture unless an actual implementation issue requires it.

Our objective is clear:

**Build a production-grade Distributed Agent Execution Platform while developing the engineering judgement, distributed systems depth and AI infrastructure expertise expected of a Staff AI Engineer.**