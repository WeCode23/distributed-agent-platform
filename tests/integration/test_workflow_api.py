from uuid import UUID

from fastapi.testclient import TestClient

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
        json={"workflow_type": "change_request"},
    )

    assert response.status_code == 422


def test_submit_workflow_rejects_unexpected_field():
    response = client.post(
        "/api/v1/workflows",
        json={
            "workflow_type": "change_request",
            "input_payload": {},
            "unexpected": "value",
        },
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