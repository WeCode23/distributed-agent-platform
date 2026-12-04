from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from daep_platform.schemas.workflow import (
	WorkflowSubmission,
	WorkflowSubmissionResponse,
)


def test_valid_workflow_submission() -> None:
	submission = WorkflowSubmission(
		workflow_type="research",
		input_payload={"topic": "distributed systems"},
	)

	assert submission.workflow_type == "research"
	assert submission.input_payload == {"topic": "distributed systems"}


def test_workflow_submission_accepts_json_object_payload() -> None:
	submission = WorkflowSubmission(
		workflow_type="research",
		input_payload={"topic": "distributed systems", "options": {"depth": 2}},
	)

	assert submission.input_payload == {
		"topic": "distributed systems",
		"options": {"depth": 2},
	}


@pytest.mark.parametrize(
	"payload",
	[
		["distributed systems"],
		"distributed systems",
		42,
		True,
		None,
	],
	ids=["array", "string", "number", "boolean", "null"],
)
def test_workflow_submission_accepts_json_value_payload(payload: object) -> None:
	submission = WorkflowSubmission(workflow_type="research", input_payload=payload)

	assert submission.input_payload == payload


def test_workflow_submission_requires_workflow_type() -> None:
	with pytest.raises(ValidationError, match="workflow_type"):
		WorkflowSubmission(input_payload={"topic": "distributed systems"})


def test_workflow_submission_rejects_empty_workflow_type() -> None:
	with pytest.raises(ValidationError, match="workflow_type"):
		WorkflowSubmission(
			workflow_type="",
			input_payload={"topic": "distributed systems"},
		)


def test_workflow_submission_rejects_non_string_workflow_type() -> None:
	with pytest.raises(ValidationError, match="workflow_type"):
		WorkflowSubmission(
			workflow_type=123,
			input_payload={"topic": "distributed systems"},
		)


def test_workflow_submission_requires_input_payload() -> None:
	with pytest.raises(ValidationError, match="input_payload"):
		WorkflowSubmission(workflow_type="research")


def test_workflow_submission_rejects_unexpected_field() -> None:
	with pytest.raises(ValidationError, match="unexpected_field"):
		WorkflowSubmission(
			workflow_type="research",
			input_payload={"topic": "distributed systems"},
			unexpected_field=True,
		)


def test_valid_workflow_submission_response_contains_uuid_and_status() -> None:
	workflow_id = uuid4()

	response = WorkflowSubmissionResponse(
		workflow_id=workflow_id,
		status="accepted",
	)

	assert response.workflow_id == workflow_id
	assert isinstance(response.workflow_id, UUID)
	assert response.status == "accepted"
