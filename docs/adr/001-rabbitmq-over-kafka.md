
# ADR-001: RabbitMQ over Kafka

## Status
Accepted

## Context
DAEP requires reliable asynchronous task distribution between
the API/orchestrator and distributed execution workers.

The initial workload requires task queuing, acknowledgment,
retry handling and competing consumers.

High-throughput event streaming is not an initial requirement.

## Decision
Use RabbitMQ as the initial message broker.

## Alternatives
- Kafka
- Redis Streams
- Synchronous API-to-worker execution

## Consequences

Positive:
- Native queue-based task distribution.
- Message acknowledgment and redelivery.
- Competing consumers.
- Lower initial operational complexity for this workload.

Negative:
- Requires careful handling of duplicate deliveries.
- Queue management and broker availability become operational concerns.
- Kafka may be more suitable if future requirements shift toward
  high-throughput event streaming and replayable event logs.

## Revisit When
DAEP requires large-scale event streaming, long-term event retention,
or independent replay of event streams.
