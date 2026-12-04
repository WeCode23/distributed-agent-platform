# DAEP — Day 2 Learning & Engineering Summary

**Project:** Distributed Agent Execution Platform (DAEP)  
**Date:** 4 December 2026  
**Status:** Day 2 foundation completed; transactional workflow acceptance remains unfinished.

---

## 1. Day 2 objective

Day 1 established the architecture, database design, migrations, and infrastructure.

The objective of Day 2 was to begin turning that design into a working Python application.

Specifically, we wanted to establish:

1. A maintainable Python project structure.
2. A FastAPI application.
3. PostgreSQL connectivity through asynchronous SQLAlchemy.
4. Pydantic request and response schemas.
5. Database ORM models.
6. Request idempotency and fingerprinting.
7. The foundation for transactional workflow acceptance.

The important distinction: Day 2 was primarily about establishing the application and persistence foundation. We have not completed the actual database-backed workflow acceptance operation.

---

# 2. Python development environment

### What we configured

We installed Python 3.12 using `uv`.

```bash
uv python install 3.12
uv venv --python 3.12
source .venv/bin/activate
```

We use `uv` for dependency and virtual environment management.

### Why Python 3.12?

We selected a consistent Python version for the project rather than relying on whichever version happens to be installed on the machine.

This improves reproducibility across development and deployment environments.

### Project configuration

The `pyproject.toml` file defines:

- Project metadata.
- Python version requirements.
- Runtime dependencies.
- Development dependencies.
- Pytest configuration.
- Ruff configuration.
- Python package discovery.

Important dependencies:

| Dependency | Purpose |
|---|---|
| FastAPI | HTTP API framework |
| Uvicorn | ASGI server |
| Pydantic | Request and response validation |
| Pydantic Settings | Environment-based configuration |
| SQLAlchemy | Database ORM and SQL execution |
| asyncpg | Asynchronous PostgreSQL driver |
| pytest | Automated testing |
| pytest-asyncio | Async test support |
| httpx2 | HTTP testing support |
| Ruff | Linting and code quality |

Commands used:

```bash
uv lock
uv sync --all-groups
```

**What to remember:** `pyproject.toml` declares dependencies and project configuration; `uv.lock` records resolved dependency versions.

---

# 3. Application configuration

### File: `daep_platform/config.py`

We created centralized application configuration using Pydantic Settings.

Important settings:

- `app_name`
- `app_env`
- `debug`
- `database_url`
- `rabbitmq_url`

The application reads configuration from `.env`.

Example:

```env
APP_NAME=DAEP
APP_ENV=development
DEBUG=true

DATABASE_URL=postgresql+asyncpg://daep:daep_local_dev@localhost:5432/daep

RABBITMQ_URL=amqp://daep:daep_local_dev@localhost:5672/
```

### Why centralize configuration?

Imagine the database URL is hardcoded in five different Python files.

If the database changes, we must update all five places.

Centralized configuration gives us one place to manage environment-specific settings.

We also used:

```python
@lru_cache
def get_settings() -> Settings:
    return Settings()
```

`lru_cache` ensures that the settings object is reused instead of being reconstructed every time the function is called.

**Important:** `.env` contains local credentials and must not be committed to Git. Ensure it is covered by `.gitignore`.

---

# 4. Asynchronous PostgreSQL connectivity

### File: `daep_platform/persistence/database.py`

We created the SQLAlchemy asynchronous database engine.

The implementation contains three important components.

### A. Async engine

```python
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_size=10,
    max_overflow=5,
    pool_pre_ping=True,
)
```

The engine manages database connectivity and connection pooling.

### B. Async session factory

```python
AsyncSessionFactory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
```

An SQLAlchemy session represents a unit of interaction with the database.

It is used to:

- Execute SQL queries.
- Insert records.
- Update records.
- Delete records.
- Manage transactions.

### C. Session dependency

```python
async def get_db_session():
    async with AsyncSessionFactory() as session:
        yield session
```

This provides a session to API endpoints through FastAPI dependency injection.

The session is closed after the request finishes.

### Connection pooling: what we learned

Our configuration:

```python
pool_size=10
max_overflow=5
```

This means one application process can have up to 15 database connections through this pool.

If four processes run independently:

`4 × 15 = 60` potential connections.

Important distinction:

- Pooling is per process.
- Pools create connections as needed.
- They are not one globally shared pool.
- PostgreSQL has a finite connection budget.

At higher scale, we may consider PgBouncer.

### Database connectivity test

We successfully executed:

```sql
SELECT 1;
```

using an asynchronous SQLAlchemy session.

This verified that Python could connect to PostgreSQL and execute a query.

---

# 5. Project package structure

We established the following structure:

```text
distributed-agent-platform/
│
├── daep_platform/
│   ├── __init__.py
│   ├── config.py
│   │
│   ├── persistence/
│   │   ├── __init__.py
│   │   ├── database.py
│   │   │
│   │   └── models/
│   │       ├── __init__.py
│   │       ├── base.py
│   │       ├── enums.py
│   │       ├── artifact.py
│   │       ├── execution_attempt.py
│   │       ├── outbox_event.py
│   │       ├── tool_execution.py
│   │       ├── workflow.py
│   │       ├── workflow_checkpoint.py
│   │       └── workflow_step.py
│   │
│   └── schemas/
│       └── workflow.py
│
├── services/
│   ├── __init__.py
│   ├── workflow_service.py
│   ├── idempotency.py
│   │
│   └── api/
│       ├── __init__.py
│       ├── main.py
│       ├── dependencies.py
│       └── routes/
│           └── workflows.py
│
├── tests/
│   ├── unit/
│   └── integration/
│
├── migrations/
│   ├── 001_initial_schema.sql
│   └── 002_add_request_fingerprint.sql
│
├── .env
├── .gitignore
├── pyproject.toml
└── uv.lock
```

### Why is the package named `daep_platform`?

Initially, we used `platform/`.

However, Python already has a standard library module named `platform`.

Using the same name can cause import conflicts.

We therefore renamed our package to `daep_platform`.

This is a useful Python engineering lesson: avoid package names that conflict with standard library modules.

---

# 6. SQLAlchemy ORM models

We created seven ORM models corresponding to the database schema designed on Day 1.

### A. WorkflowRequest

**File:** `workflow.py`

Represents a workflow submitted to DAEP.

Important fields:

- `workflow_id`
- `workflow_type`
- `idempotency_key`
- `request_fingerprint`
- `wf_status`
- `input_payload`
- `output_payload`
- `policy`
- `created_at`
- `updated_at`

This is the primary record representing the lifecycle of a workflow.

### B. WorkflowStep

**File:** `workflow_step.py`

Represents an individual execution step within a workflow.

Important fields:

- `step_id`
- `workflow_id`
- `step_order`
- `step_name`
- `step_status`
- `step_input`
- `step_output`
- `attempt_count`
- `lease_owner`
- `lease_expires_at`
- `fencing_token`

This table will eventually support distributed execution, retries, and worker ownership.

### C. ExecutionAttempt

**File:** `execution_attempt.py`

Represents one attempt to execute a workflow step.

Why do we need a separate table?

Suppose a step fails twice and succeeds on the third attempt.

We should preserve all three attempts rather than overwrite the previous execution information.

This gives us an execution history.

### D. ToolExecution

**File:** `tool_execution.py`

Tracks individual tool invocations made during an execution attempt.

For example:

- Database lookup.
- External API call.
- Enterprise system operation.
- Agent tool invocation.

It has a composite unique constraint:

```text
(tool_name, idempotency_key)
```

This means the same idempotency key can be reused by different tools, but not duplicated for the same tool.

A future tool execution service must also detect when the same tool and key are submitted with different input payloads.

### E. OutboxEvent

**File:** `outbox_event.py`

This is one of the most important components of our distributed architecture.

It records events that need to be published to RabbitMQ.

Important fields:

- `event_id`
- `workflow_id`
- `event_type`
- `payload`
- `publication_status`
- `attempts`
- `locked_by`
- `locked_until`
- `last_error`
- `created_at`
- `published_at`

We discussed why `locked_by` and `locked_until` matter:

A publisher can claim an event temporarily.

If that publisher crashes, another publisher can reclaim the event after the lease expires.

We also learned that at-least-once publication can produce duplicate messages. Consumers must therefore be idempotent.

### F. WorkflowCheckpoint

**File:** `workflow_checkpoint.py`

Stores versioned execution state.

Why version it?

Suppose a workflow executes five steps and then crashes.

We need a durable checkpoint to determine where execution can safely resume.

Keeping checkpoint history also helps with debugging and recovery.

### G. Artifact

**File:** `artifact.py`

Tracks artifacts generated during workflow execution.

Large artifact contents should eventually live in S3-compatible object storage rather than directly in PostgreSQL.

PostgreSQL stores metadata such as:

- Object key.
- Checksum.
- Content type.
- Size.
- Upload status.

### ORM base class

**File:** `models/base.py`

We created a shared SQLAlchemy declarative base:

```python
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
```

All ORM models inherit from this base.

We also created `models/__init__.py` to register the models.

We verified that SQLAlchemy metadata recognized all seven tables.

---

# 7. Workflow API foundation

### File: `services/api/main.py`

We created the FastAPI application and registered the workflow router.

We also created:

```text
GET /health
POST /api/v1/workflows
```

The health endpoint returns:

```json
{
  "status": "healthy"
}
```

The workflow submission endpoint accepts a request and returns HTTP 202.

### Why HTTP 202?

HTTP 202 Accepted means:

The server has accepted the request for processing, but processing is not necessarily complete.

This is appropriate for DAEP because agent execution may take seconds or minutes.

We should not keep the HTTP request open while a long-running agent workflow executes.

### Request schema

**File:** `daep_platform/schemas/workflow.py`

```python
class WorkflowSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workflow_type: str = Field(min_length=1, max_length=100)
    input_payload: JsonValue
```

We deliberately selected `JsonValue`.

Why?

The platform boundary should accept any valid JSON-compatible payload:

- Object.
- Array.
- String.
- Number.
- Boolean.
- Null.

Workflow-specific validation can happen later.

We initially considered restricting the payload to JSON objects, but decided that this would unnecessarily constrain the platform API.

### Response schema

```python
class WorkflowSubmissionResponse(BaseModel):
    workflow_id: UUID
    status: str
```

The workflow ID is generated by DAEP.

---

# 8. Idempotency: an important distributed systems concept

This was one of the major design discussions on Day 2.

### The problem

Imagine a client submits a workflow.

DAEP accepts the request, but the response gets lost due to a network failure.

The client does not know whether the workflow was accepted.

It retries the request.

Without idempotency, DAEP might create two workflows for the same logical request.

That could result in duplicate execution and potentially duplicate business operations.

### Our decision

The client generates an `Idempotency-Key` and sends it in the HTTP request header.

Example:

```http
POST /api/v1/workflows
Idempotency-Key: request-12345
```

DAEP uses this key to identify retries.

The database has a unique constraint on `idempotency_key`.

### Expected behavior

| Situation | Expected behavior |
|---|---|
| New key | Create a new workflow |
| Same key, same request | Return the existing workflow ID |
| Same key, different request | Return HTTP 409 Conflict |

### Three identifiers to distinguish

These identifiers have different responsibilities:

| Identifier | Purpose |
|---|---|
| Idempotency key | Identifies a logical client request and its retries |
| Workflow ID | Identifies a DAEP workflow |
| Request/trace ID | Helps trace a particular HTTP request across services |

They should not be treated as interchangeable.

---

# 9. Request fingerprinting

### File: `services/idempotency.py`

A key alone is not enough.

Suppose the client sends:

```json
{
  "workflow_type": "change_request",
  "input_payload": {
    "change_id": "CR-1001"
  }
}
```

Later, the client accidentally reuses the same idempotency key with:

```json
{
  "workflow_type": "change_request",
  "input_payload": {
    "change_id": "CR-2001"
  }
}
```

We must not treat these as the same request.

### Our solution: SHA-256 fingerprint

We create a canonical representation of the request.

```python
canonical_payload = json.dumps(
    {
        "workflow_type": workflow_type,
        "input_payload": input_payload,
    },
    sort_keys=True,
    separators=(",", ":"),
    ensure_ascii=False,
    allow_nan=False,
)
```

Then:

```python
hashlib.sha256(
    canonical_payload.encode("utf-8")
).hexdigest()
```

### Why canonical JSON?

JSON objects can contain the same data in different key orders.

For example:

```json
{"a": 1, "b": 2}
```

and:

```json
{"b": 2, "a": 1}
```

These represent equivalent JSON objects.

Using `sort_keys=True` ensures that key order does not change the fingerprint.

Using compact separators avoids unnecessary whitespace differences.

`allow_nan=False` prevents non-standard JSON floating-point values such as NaN.

### Fingerprint migration

We created:

```text
migrations/002_add_request_fingerprint.sql
```

It adds:

```sql
request_fingerprint CHAR(64)
```

and a check constraint ensuring that non-null fingerprints contain 64 lowercase hexadecimal characters.

We also aligned the ORM mapping with `CHAR(64)` and the corresponding constraint.

The column is currently nullable to allow compatibility with any older records. New application-created workflows should always receive a fingerprint.

### Tests written

We tested:

1. Same logical payload with different key ordering produces the same fingerprint.
2. Different payloads produce different fingerprints.
3. Different workflow types produce different fingerprints.
4. NaN is rejected.

---

# 10. FastAPI dependency injection and Python typing

We encountered a Ruff warning while injecting the database session.

Initially, we used:

```python
session: AsyncSession = Depends(get_db_session)
```

Ruff reported B008 because a function call was being used as a default argument.

FastAPI supports this pattern, but we chose the cleaner `Annotated` approach.

```python
session: Annotated[
    AsyncSession,
    Depends(get_db_session),
]
```

We also used `Annotated` for the idempotency header.

This separates the actual Python type from the FastAPI dependency metadata.

**Learning:** `Annotated` is useful for attaching framework metadata to a Python type without changing the underlying type.

---

# 11. Testing and code quality

Throughout Day 2, we repeatedly ran:

```bash
uv run ruff check .
uv run pytest
```

We resolved:

- Import sorting issues.
- Duplicate imports.
- Missing imports.
- Ruff B008 dependency-injection warning.
- Schema validation test assumptions.
- Test dependency compatibility issues.

We also verified:

- Python settings load correctly.
- PostgreSQL connectivity works.
- ORM metadata registers seven models.
- FastAPI endpoints respond correctly.
- Missing required request fields are rejected.
- Unexpected request fields are rejected.
- Missing idempotency header is rejected.
- The API returns HTTP 202 for a valid submission.

The test suite passed at the end of the completed foundation work.

---

# 12. What we have NOT completed

This distinction is important. We must not mistake a working API skeleton for a completed workflow submission system.

The following implementation is still pending:

### A. Database-backed workflow acceptance

Currently, `services/workflow_service.py` has been given a database session and its signature has been prepared.

The actual database insertion logic has not yet been completed.

### B. Idempotency enforcement in the service

Fingerprint generation exists, but the service must still:

- Check the idempotency key.
- Compare the fingerprint.
- Return the existing workflow for identical retries.
- Return HTTP 409 for a different request using the same key.

### C. Transactional outbox insertion

The workflow record and outbox event must be inserted in one PostgreSQL transaction.

### D. Database-backed integration tests

We still need to verify:

- New workflow creation.
- Duplicate request behavior.
- Conflicting request behavior.
- Outbox event creation.
- Transaction rollback when an operation fails.

### E. RabbitMQ publication

Not implemented yet.

The API should not publish directly to RabbitMQ. A separate publisher will eventually read pending outbox events and publish them reliably.

---

# 13. Tomorrow's starting point — Day 2 consolidation

**Do not begin by copying the next implementation.**

Start with understanding the complete request lifecycle:

```text
Client
  |
  | POST /api/v1/workflows
  | Idempotency-Key
  v
FastAPI Router
  |
  | Validate request
  | Inject database session
  v
Workflow Service
  |
  | Generate fingerprint
  | Check idempotency
  | Create workflow
  | Create outbox event
  v
PostgreSQL Transaction
  |
  | COMMIT
  v
HTTP 202 Accepted
```

Tomorrow's learning session:

| Activity | Goal |
|---|---|
| Revisit the request lifecycle | Understand how the components connect |
| Review API → service → database | Understand responsibility boundaries |
| Study idempotency | Understand retry safety |
| Study database transactions | Understand atomicity |
| Study transactional outbox | Understand reliable event publication |
| Explain the design back | Confirm independent understanding |

Only after this consolidation should we implement the service.

---

# 14. Day 2 key takeaways

By the end of this work, the following concepts should be familiar:

1. **FastAPI:** Handles incoming HTTP requests and validates the API contract.
2. **Pydantic:** Validates and structures application data.
3. **SQLAlchemy AsyncSession:** Provides asynchronous database interaction.
4. **Connection pooling:** Reuses database connections and requires capacity planning.
5. **ORM:** Maps Python classes to relational database tables.
6. **Dependency injection:** Provides reusable resources such as database sessions.
7. **Idempotency:** Prevents duplicate logical operations when clients retry requests.
8. **SHA-256 fingerprinting:** Detects whether the same idempotency key is being reused with different request content.
9. **HTTP 202:** Acknowledges accepted asynchronous work without claiming completion.
10. **Transactional outbox:** Keeps database state changes and event creation atomic.

## Final Day 2 status

**Completed:** Python environment, configuration, asynchronous database connectivity, FastAPI foundation, Pydantic schemas, seven ORM models, idempotency design, fingerprinting, and associated tests.

**Pending:** Database-backed workflow acceptance, transactional outbox insertion, and the corresponding integration tests.

**Engineering principle for Day 3:** Understand the design first, implement second, test third.

The objective is not merely to finish DAEP. The objective is to become capable of independently designing, explaining, implementing, and operating a production-grade distributed agent platform.
