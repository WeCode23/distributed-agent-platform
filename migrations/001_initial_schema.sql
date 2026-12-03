
-- DAEP: Initial database schema
-- PostgreSQL

CREATE TABLE workflow_requests (
    workflow_id UUID PRIMARY KEY,
    workflow_type VARCHAR(100) NOT NULL,
    idempotency_key VARCHAR(255) NOT NULL UNIQUE,
    wf_status VARCHAR(30) NOT NULL DEFAULT 'PENDING'
        CHECK (wf_status IN (
            'PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED'
        )),
    input_payload JSONB NOT NULL,
    output_payload JSONB,
    policy JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE workflow_steps (
    step_id UUID PRIMARY KEY,
    workflow_id UUID NOT NULL
        REFERENCES workflow_requests(workflow_id),
    step_order INTEGER NOT NULL CHECK (step_order > 0),
    step_name VARCHAR(150) NOT NULL,
    step_status VARCHAR(30) NOT NULL DEFAULT 'PENDING'
        CHECK (step_status IN (
            'PENDING', 'RUNNING', 'COMPLETED', 'FAILED'
        )),
    step_input JSONB,
    step_output JSONB,
    attempt_count INTEGER NOT NULL DEFAULT 0
        CHECK (attempt_count >= 0),
    lease_owner VARCHAR(150),
    lease_expires_at TIMESTAMPTZ,
    fencing_token BIGINT NOT NULL DEFAULT 0
        CHECK (fencing_token >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_workflow_step_order
        UNIQUE (workflow_id, step_order)
);

CREATE TABLE execution_attempts (
    execution_id UUID PRIMARY KEY,
    step_id UUID NOT NULL REFERENCES workflow_steps(step_id),
    attempt_number INTEGER NOT NULL CHECK (attempt_number > 0),
    worker_id VARCHAR(150) NOT NULL,
    fencing_token BIGINT NOT NULL,
    attempt_status VARCHAR(30) NOT NULL DEFAULT 'RUNNING'
        CHECK (attempt_status IN (
            'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED'
        )),
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    error_message TEXT,

    CONSTRAINT uq_step_attempt
        UNIQUE (step_id, attempt_number)
);

CREATE TABLE tool_executions (
    tool_id UUID PRIMARY KEY,
    execution_id UUID NOT NULL
        REFERENCES execution_attempts(execution_id),
    tool_name VARCHAR(150) NOT NULL,
    idempotency_key VARCHAR(255) NOT NULL,
    invocation_status VARCHAR(30) NOT NULL DEFAULT 'PENDING'
        CHECK (invocation_status IN (
            'PENDING', 'RUNNING', 'COMPLETED', 'FAILED'
        )),
    input_payload JSONB,
    output_payload JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,

    CONSTRAINT uq_tool_idempotency
        UNIQUE (tool_name, idempotency_key)
);

CREATE TABLE outbox_events (
    event_id UUID PRIMARY KEY,
    workflow_id UUID NOT NULL
        REFERENCES workflow_requests(workflow_id),
    event_type VARCHAR(150) NOT NULL,
    payload JSONB NOT NULL,
    publication_status VARCHAR(30) NOT NULL DEFAULT 'PENDING'
        CHECK (publication_status IN ('PENDING', 'PUBLISHED')),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    locked_by VARCHAR(150),
    locked_until TIMESTAMPTZ,
    last_error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    published_at TIMESTAMPTZ
);

CREATE TABLE workflow_checkpoints (
    checkpoint_id UUID PRIMARY KEY,
    workflow_id UUID NOT NULL
        REFERENCES workflow_requests(workflow_id),
    step_id UUID NOT NULL REFERENCES workflow_steps(step_id),
    version INTEGER NOT NULL CHECK (version > 0),
    state JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_workflow_checkpoint_version
        UNIQUE (workflow_id, version)
);

CREATE TABLE artifacts (
    artifact_id UUID PRIMARY KEY,
    workflow_id UUID NOT NULL
        REFERENCES workflow_requests(workflow_id),
    step_id UUID NOT NULL REFERENCES workflow_steps(step_id),
    object_key TEXT NOT NULL UNIQUE,
    checksum VARCHAR(64),
    content_type VARCHAR(150),
    size_bytes BIGINT CHECK (size_bytes >= 0),
    artifact_status VARCHAR(30) NOT NULL DEFAULT 'PENDING'
        CHECK (artifact_status IN (
            'PENDING', 'UPLOADED', 'VERIFIED'
        )),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Query and execution indexes

CREATE INDEX idx_workflow_steps_execution
    ON workflow_steps(workflow_id, step_order);

CREATE INDEX idx_workflow_steps_pending
    ON workflow_steps(step_status)
    WHERE step_status = 'PENDING';

CREATE INDEX idx_execution_attempts_step
    ON execution_attempts(step_id, attempt_number);

CREATE INDEX idx_tool_executions_attempt
    ON tool_executions(execution_id);

CREATE INDEX idx_outbox_pending
    ON outbox_events(created_at)
    WHERE publication_status = 'PENDING';

CREATE INDEX idx_checkpoints_workflow
    ON workflow_checkpoints(workflow_id, version DESC);

CREATE INDEX idx_artifacts_workflow
    ON artifacts(workflow_id);
