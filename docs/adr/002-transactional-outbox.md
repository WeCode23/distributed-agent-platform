
# ADR-002: Transactional Outbox Pattern

## Status
Accepted

## Context
DAEP must persist workflow metadata and publish execution events.

A direct database write followed by a message-broker publish
creates a dual-write consistency problem.

## Decision
Use the Transactional Outbox pattern.

The API transaction writes:
1. Workflow metadata.
2. An outbox event.

A separate publisher reads pending outbox events and publishes
them to RabbitMQ.

## Consequences

Positive:
- Workflow persistence and event creation are atomic.
- Prevents acknowledged database writes from losing their
  corresponding publication intent.

Negative:
- Publication is at-least-once, not exactly-once.
- Consumers must be idempotent.
- Publisher retries and stale event claims must be handled.

## Revisit When
The workload requires changes to event ordering, partitioning,
or publication throughput.
