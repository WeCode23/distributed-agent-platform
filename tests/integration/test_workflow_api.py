from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from daep_platform.persistence.models.outbox_event import OutboxEvent
from daep_platform.persistence.models.workflow import WorkflowRequest
from services.api.main import app

client = TestClient(app)


def test_submit_workflow_returns_202():
    response = client.post(
        "/api/v1/workflows",
        headers={"Idempotency-Key": "test-request-001"},
        json={
            "workflow_type": "change_request",
            "input_payload": {
                "change_id": "CR-1001",
                "description": "Update vehicle configuration",
            },
        },
    )

    assert response.status_code == 202

    body = response.json()
    assert body["status"] == "accepted"
    UUID(body["workflow_id"])


def test_submit_workflow_rejects_missing_payload():
    response = client.post(
        "/api/v1/workflows",
        headers={"Idempotency-Key": "test-request-001"},
        json={"workflow_type": "change_request"},
    )

    assert response.status_code == 422


def test_submit_workflow_rejects_unexpected_field():
    response = client.post(
        "/api/v1/workflows",
        headers={"Idempotency-Key": "test-request-001"},
        json={
                "workflow_type": "change_request",
                "input_payload": {},
                "unexpected": "value",
            },
        )

    assert response.status_code == 422
    
@pytest.mark.parametrize(
	"payload",
    [
        {
            "workflow_type": "change_request",
            "input_payload": {},
            "unexpected_field": True,
        },
    ],
)
def test_submit_workflow_rejects_unexpected_field_v2(payload):
    response = client.post(
        "/api/v1/workflows",
        headers={"Idempotency-Key": "test-request-001"},
        json=payload,
        )

    assert response.status_code == 422
    
def test_submit_workflow_rejects_missing_idempotency_key():
    response = client.post(
        "/api/v1/workflows",
        json={
            "workflow_type": "change_request",
            "input_payload": {},
        },
    )

    assert response.status_code == 422

def test_duplicate_submission_returns_existing_workflow():
    idempotency_key = str(uuid4())

    payload = {
        "workflow_type": "change_request",
        "input_payload": {
            "change_id": "CR-2001",
            "description": "Update vehicle configuration",
        },
    }
    
    payload2 = {
            "workflow_type": "change_request",
            "input_payload": {
                "change_id": "CR-2001",
                "description": "Update vehicle configuration V2",
            },
        }

    first_response = client.post(
        "/api/v1/workflows",
        headers={"Idempotency-Key": idempotency_key},
        json=payload,
    )

    second_response = client.post(
        "/api/v1/workflows",
        headers={"Idempotency-Key": idempotency_key},
        json=payload,
    )
    
    third_response = client.post(
            "/api/v1/workflows",
            headers={"Idempotency-Key": idempotency_key},
            json=payload2,
        )

    assert first_response.status_code == 202
    assert second_response.status_code == 202

    assert (
        first_response.json()["workflow_id"]
        == second_response.json()["workflow_id"]
    )

    assert third_response.status_code == 409
    
    
    
@pytest.mark.asyncio
async def test_outbox_failure_rolls_back_workflow(test_session_factory):
    idempotency_key = str(uuid4())

    def fail_before_outbox_flush(session, flush_context, instances):
        if any(isinstance(obj, OutboxEvent) for obj in session.new):
            raise RuntimeError("Simulated outbox failure")

    event.listen(Session, "before_flush", fail_before_outbox_flush)

    try:
        with pytest.raises(RuntimeError, match="Simulated outbox failure"):
            client.post(
                "/api/v1/workflows",
                headers={"Idempotency-Key": idempotency_key},
                json={
                    "workflow_type": "change_request",
                    "input_payload": {"change_id": "CR-3001"},
                },
            )
    finally:
        event.remove(Session, "before_flush", fail_before_outbox_flush)

    async with test_session_factory() as session:
        result = await session.execute(
            select(WorkflowRequest).where(
                WorkflowRequest.idempotency_key == idempotency_key
            )
        )
        assert result.scalar_one_or_none() is None
