import pytest

from services.idempotency import generate_request_fingerprint


def test_same_payload_generates_same_fingerprint():
    first = generate_request_fingerprint(
        "change_request",
        {"change_id": "CR-1001", "priority": "high"},
    )

    second = generate_request_fingerprint(
        "change_request",
        {"priority": "high", "change_id": "CR-1001"},
    )

    assert first == second


def test_different_payload_generates_different_fingerprint():
    first = generate_request_fingerprint(
        "change_request",
        {"change_id": "CR-1001"},
    )

    second = generate_request_fingerprint(
        "change_request",
        {"change_id": "CR-1002"},
    )

    assert first != second


def test_different_workflow_type_generates_different_fingerprint():
    first = generate_request_fingerprint(
        "change_request",
        {"change_id": "CR-1001"},
    )

    second = generate_request_fingerprint(
        "approval_request",
        {"change_id": "CR-1001"},
    )

    assert first != second


def test_non_finite_number_is_rejected():
    with pytest.raises(ValueError):
        generate_request_fingerprint(
            "change_request",
            {"value": float("nan")},
        )