from uuid import UUID

from fastapi.testclient import TestClient

from services.api.main import app

client = TestClient(app)


def test_submit_workflow_returns_accepted_response() -> None:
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
    workflow_id = UUID(body["workflow_id"])
    assert str(workflow_id) == body["workflow_id"]
    assert body["status"] == "accepted"


def test_submit_workflow_rejects_invalid_request() -> None:
    response = client.post(
        "/api/v1/workflows",
        json={"workflow_type": "", "input_payload": {}},
    )

    assert response.status_code == 422
