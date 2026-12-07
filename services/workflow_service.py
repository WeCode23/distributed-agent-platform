
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from daep_platform.persistence.models.outbox_event import OutboxEvent
from daep_platform.persistence.models.workflow import WorkflowRequest
from daep_platform.schemas.workflow import (
    WorkflowSubmission,
    WorkflowSubmissionResponse,
)
from services.idempotency import generate_request_fingerprint


async def accept_workflow(
    submission: WorkflowSubmission,
    idempotency_key: str,
    session: AsyncSession,
) -> WorkflowSubmissionResponse:
    fingerprint = generate_request_fingerprint(
        submission.workflow_type,
        submission.input_payload,
    )

    workflow_id = uuid4()

    async with session.begin():
        statement = (
            insert(WorkflowRequest)
            .values(
                workflow_id=workflow_id,
                workflow_type=submission.workflow_type,
                idempotency_key=idempotency_key,
                request_fingerprint=fingerprint,
                input_payload=submission.input_payload,
            )
            .on_conflict_do_nothing(
                index_elements=[WorkflowRequest.idempotency_key]
            )
            .returning(WorkflowRequest.workflow_id)
        )

        result = await session.execute(statement)
        created_workflow_id = result.scalar_one_or_none()

        if created_workflow_id is None:
            existing_result = await session.execute(
                select(WorkflowRequest).where(
                    WorkflowRequest.idempotency_key == idempotency_key
                )
            )
            existing_workflow = existing_result.scalar_one()

            if existing_workflow.request_fingerprint != fingerprint:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Idempotency key has already been used "
                        "with a different request payload."
                    ),
                )

            workflow_id = existing_workflow.workflow_id

        else:
            event = OutboxEvent(
                event_id=uuid4(),
                workflow_id=workflow_id,
                event_type="workflow.submitted",
                payload={
                    "workflow_id": str(workflow_id),
                    "workflow_type": submission.workflow_type,
                },
            )

            session.add(event)

    return WorkflowSubmissionResponse(
        workflow_id=workflow_id,
        status="accepted",
    )
