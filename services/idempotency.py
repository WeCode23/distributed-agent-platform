import hashlib
import json
from typing import Any


def generate_request_fingerprint(
    workflow_type: str,
    input_payload: Any,
) -> str:
    canonical_payload = json.dumps(
        {
            "workflow_type": workflow_type,
            "input_payload": input_payload,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )

    return hashlib.sha256(
        canonical_payload.encode("utf-8")
    ).hexdigest()