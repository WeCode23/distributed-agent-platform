from typing import Annotated

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.ext.asyncio import AsyncSession

from daep_platform.persistence.database import get_db_session
from daep_platform.schemas.workflow import (
    WorkflowSubmission,
    WorkflowSubmissionResponse,
)
from services.workflow_service import accept_workflow

router = APIRouter(prefix="/api/v1/workflows", tags=["workflows"])


@router.post(
    "",
    response_model=WorkflowSubmissionResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def submit_workflow(
    submission: WorkflowSubmission,
    idempotency_key: Annotated[
        str,
        Header(
            alias="Idempotency-Key",
            min_length=1,
            max_length=255,
        ),
    ],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkflowSubmissionResponse:
    return await accept_workflow(submission, idempotency_key, session)