
flowchart TB
    Client[Enterprise Client]
    API[FastAPI Service]

    DB[(PostgreSQL)]
    OUTBOX[Outbox Publisher]
    MQ[RabbitMQ]

    ORCH[Workflow Orchestrator]
    WORKER[Agent Execution Workers]

    MODEL[Model Gateway]
    TOOLS[Enterprise Tools]
    OBJ[(Object Storage)]

    GOV[Governance and Approval]
    OBS[Observability]

    Client --> API

    API -->|Transaction: workflow + outbox| DB
    OUTBOX -->|Read pending events| DB
    OUTBOX -->|Publish events| MQ

    MQ --> ORCH
    ORCH -->|Execution tasks| MQ
    MQ --> WORKER

    WORKER -->|Persist state and checkpoints| DB
    WORKER --> MODEL
    WORKER --> TOOLS
    WORKER --> OBJ

    WORKER --> GOV
    API --> OBS
    ORCH --> OBS
    WORKER --> OBS





Understand the architecture before saving
The important boundaries are:
1. FastAPI accepts requests; it does not execute long-running workflows.
2. Outbox Publisher reliably transfers publication intent from PostgreSQL to RabbitMQ.
3. Orchestrator determines what needs to execute and coordinates workflow progression.
4. Workers perform actual agent and tool execution.
5. PostgreSQL remains the authoritative source for workflow state.
6. Object Storage holds large artifacts.
7. Model Gateway and Governance provide centralized model access and execution controls.

