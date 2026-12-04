from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from daep_platform.schemas.workflow import (
    WorkflowSubmission,
    WorkflowSubmissionResponse,
)


async def accept_workflow(
    submission: WorkflowSubmission,
    idempotency_key: str,
    session: AsyncSession,
) -> WorkflowSubmissionResponse:
    """Assign an identifier and acknowledge a workflow without persisting it."""

    workflow_id = uuid4()
    
    # Next implementation:
    # 1. Create workflow record using submission.workflow_type
    # 2. Store submission.input_payload
    # 3. Create initial workflow state
    # 4. Create outbox event
    # 5. Commit transaction
    
    # TODO: Implement transactional workflow acceptance:
    # 1. Calculate request fingerprint.
    # 2. Check idempotency key.
    # 3. Create workflow record.
    # 4. Create initial workflow state.
    # 5. Create outbox event.
    # 6. Commit transaction.

    return WorkflowSubmissionResponse(
        workflow_id=workflow_id,
        status="accepted",
    )