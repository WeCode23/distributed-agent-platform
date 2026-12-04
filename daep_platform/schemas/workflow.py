from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from pydantic.types import JsonValue


class WorkflowSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workflow_type: str = Field(min_length=1, max_length=100)
    input_payload: JsonValue


class WorkflowSubmissionResponse(BaseModel):
    workflow_id: UUID
    status: str