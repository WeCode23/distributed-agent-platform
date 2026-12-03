
### **1.&#x20;**`workflow_requests`

One record per submitted workflow.

| Column          | Type           | Purpose                                        |
| --------------- | -------------- | ---------------------------------------------- |
| workflow_id     | UUID PK        | Workflow identifier                            |
| workflow_type   | VARCHAR        | 	Identify which workflow to execute          |
| idempotency_key | VARCHAR UNIQUE | Prevent duplicate submissions                  |
| wf_status       | VARCHAR        | PENDING, RUNNING, COMPLETED, FAILED, CANCELLED |
| input_payload   | JSONB          | Original request                               |
| output_payload  | JSONB          | Final result                                   |
| policy          | JSONB          | Execution policy                               |
| created_at      | TIMESTAMPTZ    | Creation time                                  |
| updated_at      | TIMESTAMPTZ    | Last update                                    |

### **2.&#x20;**`workflow_steps`

One record per executable step.

| Column           | Type        | Purpose                             |
| ---------------- | ----------- | ----------------------------------- |
| step_id          | UUID PK     | Step identifier                     |
| workflow_id      | UUID FK     | Parent workflow                     |
| step_input       | JSONB       | Persist step-specific input         |
| step_output      | JSONB       | Persist step-specific output        |
| step_order       | INTEGER     | Execution order                     |
| step_name        | VARCHAR     | Step name                           |
| step_status      | VARCHAR     | PENDING, RUNNING, COMPLETED, FAILED |
| attempt_count    | INTEGER     | Number of attempts                  |
| lease_owner      | VARCHAR     | Worker currently owning execution   |
| lease_expires_at | TIMESTAMPTZ | Lease expiry                        |
| fencing_token    | BIGINT      | Reject stale worker updates         |
| created_at       | TIMESTAMPTZ | Creation time                       |
| updated_at       | TIMESTAMPTZ | Last update                         |

Constraint: `UNIQUE(workflow_id, step_order)`.
Constraints: `step_order > 0`; `attempt_count >= 0`.

### **3.&#x20;**`execution_attempts`

One record per execution attempt.

| Column         | Type        | Purpose                                      |
| -------------- | ----------- | -------------------------------------------- |
| execution_id   | UUID PK     | Attempt identifier                           |
| step_id        | UUID FK     | Associated step                              |
| attempt_number | INTEGER     | Attempt sequence for the step; query retries |
| worker_id      | VARCHAR     | Executing worker                             |
| fencing_token  | BIGINT      | Ownership generation                         |
| attempt_status | VARCHAR     | RUNNING, COMPLETED, FAILED                   |
| started_at     | TIMESTAMPTZ | Start time                                   |
| completed_at   | TIMESTAMPTZ | Completion time                              |
| error_message  | TEXT        | Failure details                              |

Constraint: `UNIQUE(step_id, attempt_number)`.

### **4.&#x20;**`tool_executions`

Tracks external tool invocations.

| Column            | Type        | Purpose                             |
| ----------------- | ----------- | ----------------------------------- |
| tool_id           | UUID PK     | Invocation identifier               |
| execution_id      | UUID FK     | Associated attempt                  |
| tool_name         | VARCHAR     | Tool invoked                        |
| idempotency_key   | VARCHAR     | Prevent duplicate effects           |
| invocation_status | VARCHAR     | PENDING, RUNNING, COMPLETED, FAILED |
| input_payload     | JSONB       | Tool input                          |
| output_payload    | JSONB       | Tool output                         |
| created_at        | TIMESTAMPTZ | Invocation creation time            |
| completed_at      | TIMESTAMPTZ | Completion time; measure duration   |

### **5.&#x20;**`outbox_events`

Tracks events awaiting publication.

| Column             | Type        | Purpose                                   |
| ------------------ | ----------- | ----------------------------------------- |
| event_id           | UUID PK     | Event identifier                          |
| workflow_id        | UUID FK     | Associated workflow                      |
| event_type         | VARCHAR     | Event name                                |
| payload            | JSONB       | Event data                                |
| publication_status | VARCHAR     | PENDING, PUBLISHED                        |
| attempts           | INTEGER     | Publication retries                       |
| locked_by          | VARCHAR     | Publisher currently claiming the event    |
| locked_until       | TIMESTAMPTZ | Claim expiry for safe multi-publisher use |
| created_at         | TIMESTAMPTZ | Creation time                             |
| published_at       | TIMESTAMPTZ | Publication time                          |

### **6.&#x20;**`workflow_checkpoints`

Stores immutable, versioned workflow context. Each checkpoint is a recovery-history
snapshot: once inserted, its state and version are not updated; a new snapshot gets
the next version.

| Column        | Type        | Purpose                       |
| ------------- | ----------- | ----------------------------- |
| checkpoint_id | UUID PK     | Checkpoint identifier         |
| workflow_id   | UUID FK     | Associated workflow           |
| step_id       | UUID FK     | Step that produced checkpoint |
| version       | INTEGER     | Checkpoint version            |
| state         | JSONB       | Structured workflow context   |
| created_at    | TIMESTAMPTZ | Creation time                 |

Constraints: `UNIQUE(workflow_id, version)`; `version > 0`.

### **7.&#x20;**`artifacts`

Tracks large documents stored outside PostgreSQL.

| Column          | Type        | Purpose                     |
| --------------- | ----------- | --------------------------- |
| artifact_id     | UUID PK     | Artifact identifier         |
| workflow_id     | UUID FK     | Associated workflow         |
| step_id         | UUID FK     | Producing step              |
| object_key      | TEXT UNIQUE | Object-storage location     |
| content_type    | VARCHAR     | Stored document format      |
| checksum        | VARCHAR     | SHA-256                     |
| size_bytes      | BIGINT      | Artifact size               |
| artifact_status | VARCHAR     | PENDING, UPLOADED, VERIFIED |
| created_at      | TIMESTAMPTZ | Creation time               |

Constraint: `size_bytes >= 0`.

