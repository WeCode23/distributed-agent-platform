# DAEP — Day 2 Engineering Handover

**Project:** Distributed Agent Execution Platform  
**Focus:** Database-backed workflow acceptance, idempotency, transactional outbox, and reliability testing  
**Status:** Completed  
**Date:** 7 December 2026

---

## 1. Day 2 objectives

The objective was to move DAEP from a basic FastAPI application to a database-backed workflow submission service.

We wanted to establish four foundational guarantees:

1. Workflow requests are persisted reliably.
2. Duplicate client requests do not create duplicate workflows.
3. Workflow creation and outbox event creation are atomic.
4. Database integration tests behave reliably with asynchronous SQLAlchemy.

## 2. Database connectivity troubleshooting

Initially, PostgreSQL was healthy inside Docker, but Python's `asyncpg` connections from WSL failed.

### Investigation

We performed the following checks:

- PostgreSQL container health and restart status.
- PostgreSQL logs.
- `pg_isready` and direct SQL execution inside the container.
- WSL localhost resolution.
- TCP connectivity to port 5432.
- Effective SQLAlchemy database URL.
- Direct `asyncpg` connections.
- Docker port forwarding and container networking.

We established that:
- PostgreSQL itself was operational.
- Docker's port mapping was configured.
- Direct connections from WSL were failing.
- Restarting PostgreSQL and RabbitMQ through Docker Compose restored connectivity.

Command used:

```bash
docker compose restart postgres rabbitmq
```

Both asyncpg connection tests subsequently passed.

**Engineering lesson:** Diagnose infrastructure connectivity independently from application logic. A healthy database container does not necessarily mean the application can connect to it.

## 3. Database-backed workflow acceptance

Implemented in:

`services/workflow_service.py`

The `accept_workflow()` service now performs:

1. Request fingerprint generation.
2. Workflow insertion.
3. Idempotency conflict handling.
4. Outbox event creation.
5. Transaction commit.

### Workflow acceptance flow

```text
Client
  |
  | POST /api/v1/workflows
  | Idempotency-Key
  v
FastAPI
  |
  v
Workflow Service
  |
  | Generate fingerprint
  |
  v
PostgreSQL Transaction
  |
  +---- Insert workflow_requests
  |
  +---- Insert outbox_events
  |
  v
COMMIT
  |
  v
202 Accepted
```

The API acknowledges workflow acceptance only after the database transaction succeeds.

The HTTP request does not execute the long-running workflow itself.

## 4. Idempotency implementation

### Why idempotency matters

Consider this scenario:

A client submits a workflow, but the network connection times out before it receives the response.

The client cannot determine whether the server accepted the request.

It retries.

Without idempotency, DAEP could create two workflows for the same logical request.

### Our design

The client supplies an `Idempotency-Key` HTTP header.

DAEP generates a SHA-256 request fingerprint using:

- Workflow type
- Input payload

The fingerprint utility is implemented in:

`services/idempotency.py`

Canonical JSON serialization uses:

- `sort_keys=True`
- `separators=(",", ":")`
- `ensure_ascii=False`
- `allow_nan=False`

This ensures that equivalent JSON objects with different key ordering produce the same fingerprint.

### Idempotency contract

| Scenario | Expected response |
|---|---|
| First submission | 202 Accepted |
| Same key + same payload | 202, existing workflow ID |
| Same key + different payload | 409 Conflict |

### Database-level protection

The `idempotency_key` column has a unique constraint.

We use PostgreSQL:

```python
insert(WorkflowRequest)
.on_conflict_do_nothing(
    index_elements=[WorkflowRequest.idempotency_key]
)
.returning(WorkflowRequest.workflow_id)
```

This is important because application-level checks alone are insufficient when multiple requests arrive concurrently.

The database unique constraint is the final authority.

### Staff-level decision

We chose database-enforced idempotency rather than relying on an application-level:

```text
SELECT first
then INSERT
```

That approach introduces a race condition when two requests simultaneously check for the same key.

PostgreSQL's unique constraint and conflict handling provide stronger concurrency protection.

## 5. Transactional outbox implementation

### Problem: The dual-write problem

DAEP eventually needs to perform two operations:

1. Persist workflow state in PostgreSQL.
2. Publish a workflow event to RabbitMQ.

These are two independent systems.

Consider:

```text
Save workflow in PostgreSQL
          |
          v
Publish event to RabbitMQ
          |
          v
RabbitMQ unavailable
```

The workflow exists, but no event was published.

The workflow may remain stuck indefinitely.

### Our solution: Transactional Outbox

Instead of publishing directly to RabbitMQ during the API request, we persist the event in PostgreSQL.

Both records are written within one transaction:

```text
BEGIN TRANSACTION

INSERT INTO workflow_requests;

INSERT INTO outbox_events;

COMMIT;
```

If either operation fails:

```text
ROLLBACK;
```

Neither record is committed.

### Implementation details

The service uses:

- SQLAlchemy `AsyncSession`
- PostgreSQL `INSERT ... ON CONFLICT DO NOTHING`
- A single transaction using `session.begin()`
- An `OutboxEvent` ORM object
- Database-generated transaction semantics

The outbox event contains:

- Event ID
- Workflow ID
- Event type: `workflow.submitted`
- Event payload

### Staff-level architecture decision

**PostgreSQL is the source of truth for workflow acceptance.**

RabbitMQ is a downstream message transport.

We deliberately separated workflow persistence from message publication.

This avoids making the API dependent on RabbitMQ availability.

The outbox publisher will be implemented on Day 3.

## 6. Async SQLAlchemy and pytest event-loop issue

We encountered:

```text
RuntimeError:
Future attached to a different loop
```

### Root cause

Our production database engine uses connection pooling.

FastAPI's synchronous `TestClient` runs async endpoints through its own event loop.

Reusing pooled async connections across different event loops can cause this error.

### Solution: Separate test engine

We created:

`tests/conftest.py`

The test engine uses:

```python
poolclass=NullPool
```

`NullPool` does not reuse connections. It opens a connection when required and closes it when the connection is returned.

Production pooling remains unchanged:

```python
pool_size=10
max_overflow=5
pool_pre_ping=True
```

### How conftest.py works

Pytest automatically discovers `conftest.py`.

We created a fixture:

```python
@pytest.fixture(autouse=True)
def override_database_dependency():
    app.dependency_overrides[get_db_session] = override_get_db_session
    yield
    app.dependency_overrides.pop(get_db_session, None)
```

Execution:

1. Test begins.
2. FastAPI's database dependency is overridden.
3. API requests use the test session factory.
4. Test executes.
5. Original dependency override is removed.

### Staff-level decision

We isolated test infrastructure from production infrastructure.

We did not weaken production connection pooling just to accommodate the test environment.

The tests continue to use real PostgreSQL.

## 7. Failure injection and transactional atomicity testing

This was one of the most important exercises of Day 2.

We wanted to prove that a failed outbox insertion cannot leave behind a committed workflow.

### What is before_flush?

SQLAlchemy maintains pending changes in a session.

For example:

```python
session.add(event)
```

The event becomes part of:

```python
session.new
```

Before SQLAlchemy flushes pending ORM changes to the database, the `before_flush` event listener can execute custom logic.

We used this mechanism to deliberately inject a failure.

### Test implementation

The listener:

```python
def fail_before_outbox_flush(
    session,
    flush_context,
    instances,
):
    if any(
        isinstance(obj, OutboxEvent)
        for obj in session.new
    ):
        raise RuntimeError("Simulated outbox failure")
```

Registration:

```python
event.listen(
    Session,
    "before_flush",
    fail_before_outbox_flush,
)
```

The API submission is then executed while expecting the injected exception.

Afterward, we remove the listener:

```python
finally:
    event.remove(
        Session,
        "before_flush",
        fail_before_outbox_flush,
    )
```

Why is cleanup important?

The listener is registered globally on SQLAlchemy's `Session` class. Leaving it registered could cause unrelated tests to fail.

### Verification

After the exception, we query PostgreSQL:

```python
result = await session.execute(
    select(WorkflowRequest).where(
        WorkflowRequest.idempotency_key == idempotency_key
    )
)

assert result.scalar_one_or_none() is None
```

The workflow does not exist.

### Result

The test passed.

This demonstrates that the workflow INSERT and outbox INSERT participate in the same transaction and that the workflow is rolled back when the outbox flush fails.

**Important distinction:** This test validates database atomicity. It does not yet prove end-to-end RabbitMQ delivery.

## 8. Test coverage achieved

We validated:

| Test scenario | Expected behavior | Result |
|---|---|---|
| Database connectivity | SELECT 1 succeeds | Passed |
| Workflow submission | HTTP 202 | Passed |
| Missing payload | HTTP 422 | Passed |
| Unexpected request field | HTTP 422 | Passed |
| Missing idempotency key | HTTP 422 | Passed |
| Same key + same payload | Same workflow ID | Passed |
| Same key + different payload | HTTP 409 | Passed |
| Outbox insertion failure | Workflow rolled back | Passed |

Final validation:

```bash
uv run pytest -v
```

```bash
uv run ruff check .
```

Both completed successfully.

## 9. Important Staff-level engineering decisions

| Decision | Reason |
|---|---|
| PostgreSQL as lifecycle authority | Durable workflow state |
| Client-generated idempotency key | Safe client retries |
| SHA-256 request fingerprint | Detect payload changes |
| Database unique constraint | Concurrency-safe deduplication |
| PostgreSQL conflict handling | Avoid SELECT-then-INSERT race |
| Transactional outbox | Prevent workflow/event dual-write inconsistency |
| Separate publisher | Decouple API availability from RabbitMQ |
| Async SQLAlchemy | Non-blocking database operations |
| NullPool for tests | Avoid cross-event-loop connection reuse |
| Failure injection | Verify reliability guarantees rather than just happy paths |

## 10. Current architecture

```text
                  Client
                    |
                    v
               FastAPI API
                    |
                    v
             Workflow Service
                    |
                    v
              PostgreSQL
                    |
          +---------+---------+
          |                   |
          v                   v
   workflow_requests     outbox_events
          |                   |
          |                   |
          |             Day 3 Publisher
          |                   |
          |                   v
          |               RabbitMQ
          |                   |
          |                   v
          |             Day 3+ Worker
          |
          v
     Workflow State
```

The publisher and worker are not implemented yet.

## 11. Day 3 objectives

**Next milestone: Outbox Publisher + RabbitMQ**

Planned implementation:

1. Build an outbox polling service.
2. Fetch unpublished events safely.
3. Implement event claiming and locking.
4. Publish events to RabbitMQ.
5. Handle publisher crashes and message redelivery.
6. Mark events as published only after broker confirmation.
7. Test duplicate publication and recovery behavior.

Important reliability concepts to understand:

- At-least-once delivery
- Publisher confirms
- Message acknowledgments
- Idempotent consumers
- Outbox locking and leases
- Crash recovery

We must not assume exactly-once delivery merely because the transactional outbox exists.

---

## 12. Day 2 completion summary

Day 2 established the database-backed workflow acceptance foundation of DAEP.

We now have:

- Working FastAPI workflow submission.
- PostgreSQL persistence.
- Request fingerprinting.
- Idempotency handling.
- Database-enforced duplicate protection.
- Atomic workflow and outbox event creation.
- Failure-injection testing.
- A separate test database engine configuration.
- Passing unit and integration tests.

**Most important learning:** Reliable distributed systems are not built by assuming failures won't happen. They are built by defining guarantees, identifying failure boundaries, and testing those boundaries deliberately.

**Day 2: Completed.**