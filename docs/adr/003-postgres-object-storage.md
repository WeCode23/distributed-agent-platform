
# ADR-003: PostgreSQL for State and Object Storage for Artifacts

## Status
Accepted

## Context
DAEP needs durable workflow state, execution checkpoints,
structured outputs and large generated artifacts.

Storing large documents directly in relational JSONB columns
would increase database storage and operational overhead.

## Decision

PostgreSQL:
- Workflow lifecycle.
- Step execution state.
- Execution attempts.
- Tool execution records.
- Versioned checkpoints.
- Artifact metadata.

Object Storage:
- Large documents and binary artifacts.

Redis is not the authoritative persistence layer.

## Artifact Integrity
- Generate deterministic artifact IDs.
- Use deterministic object keys.
- Validate uploaded artifacts with SHA-256 checksums.
- Maintain PENDING, UPLOADED and VERIFIED lifecycle states.

## Consequences

Positive:
- Separates transactional metadata from large binary objects.
- Supports durable workflow recovery.
- Keeps database records relatively lightweight.

Negative:
- Requires coordination between database and object storage.
- Orphaned uploads need cleanup.
- Artifact verification and retry logic add complexity.

## Revisit When
Artifact volume, access patterns or retention requirements
justify a different storage strategy.
