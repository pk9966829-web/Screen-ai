from __future__ import annotations

import sys
import time
import uuid
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_real_agent_api_pair_claim_and_result_contract(tmp_path, monkeypatch):
    """Exercise the real router and SQLite runtime without launching Windows apps."""
    repository_root = Path(__file__).resolve().parents[2]
    backend_path = str(repository_root / "backend")
    if backend_path not in sys.path:
        sys.path.insert(0, backend_path)

    import agent_api
    from receipt_security import arguments_sha256, sign_receipt

    private_key = ec.generate_private_key(ec.SECP256R1())
    private_key_pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode("ascii")
    public_key_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")

    original_runtime = agent_api.runtime
    original_devices = agent_api.devices
    database_path = tmp_path / "agent-api-test.sqlite3"
    agent_api.runtime = agent_api.AgentRuntime(database_path)
    agent_api.devices = agent_api.DeviceRegistry(database_path)
    monkeypatch.setenv("VOSI_AGENT_TOKEN", "test-admin-token-with-sufficient-length")

    app = FastAPI()
    app.include_router(agent_api.router)

    try:
        with TestClient(app) as client:
            pairing_response = client.post(
                "/agent/devices/pairing",
                headers={"Authorization": "Bearer test-admin-token-with-sufficient-length"},
                json={"platform": "desktop", "label": "CHERRY AI CI desktop"},
            )
            assert pairing_response.status_code == 200
            pairing_code = pairing_response.json()["pairing"]["pairing_code"]

            complete_response = client.post(
                "/agent/devices/pair",
                json={
                    "pairing_code": pairing_code,
                    "capabilities": ["device.app.launch"],
                    "public_key_pem": public_key_pem,
                },
            )
            assert complete_response.status_code == 200
            device = complete_response.json()["device"]
            device_token = device["device_token"]
            device_headers = {"Authorization": f"Bearer {device_token}"}

            create_response = client.post(
                "/agent/tasks",
                headers={"Authorization": "Bearer test-admin-token-with-sufficient-length"},
                json={
                    "goal": "Open Notepad",
                    "steps": [{
                        "step_id": "step-notepad",
                        "title": "Launch Notepad",
                        "capability": "device.app.launch",
                        "target_platform": "desktop",
                        "arguments": {"app": "notepad"},
                    }],
                },
            )
            assert create_response.status_code == 200
            task_id = create_response.json()["task"]["task_id"]

            available_response = client.get(
                "/agent/tasks/available",
                headers=device_headers,
            )
            assert available_response.status_code == 200
            assert any(item["task_id"] == task_id for item in available_response.json()["tasks"])

            # The backend contract is task-level claim; step_id is not in this URL.
            claim_response = client.post(
                f"/agent/tasks/{task_id}/claim",
                headers=device_headers,
            )
            assert claim_response.status_code == 200
            claimed_step = claim_response.json()["step"]
            assert claimed_step["step_id"] == "step-notepad"
            assert claimed_step["arguments"] == {"app": "notepad"}
            assert claimed_step["receipt_context"] == {"account_id": ""}

            issued_at = int(time.time())
            receipt_payload = {
                "version": 1,
                "receipt_id": uuid.uuid4().hex,
                "account_id": claimed_step["receipt_context"]["account_id"],
                "device_id": device["device_id"],
                "task_id": task_id,
                "step_id": claimed_step["step_id"],
                "capability": claimed_step["capability"],
                "args_sha256": arguments_sha256(claimed_step["arguments"]),
                "success": True,
                "verified": True,
                "issued_at": issued_at,
                "expires_at": issued_at + 120,
                "evidence": {"verification": {"verified": True, "method": "integration-test"}},
            }
            signed_receipt = sign_receipt(receipt_payload, private_key_pem)

            result_response = client.post(
                f"/agent/tasks/{task_id}/steps/step-notepad/result",
                headers=device_headers,
                json={
                    "success": True,
                    "verified": True,
                    "receipt": signed_receipt,
                    "error": None,
                    "retryable": False,
                },
            )
            assert result_response.status_code == 200
            assert result_response.json()["task"]["state"] == "completed"

            # A fresh valid signature for another step must still be rejected
            # when it reuses a receipt ID that the backend has already consumed.
            second_task_response = client.post(
                "/agent/tasks",
                headers={"Authorization": "Bearer test-admin-token-with-sufficient-length"},
                json={
                    "goal": "Open Notepad again",
                    "steps": [{
                        "step_id": "step-notepad-2",
                        "title": "Launch Notepad again",
                        "capability": "device.app.launch",
                        "target_platform": "desktop",
                        "arguments": {"app": "notepad"},
                    }],
                },
            )
            assert second_task_response.status_code == 200
            second_task_id = second_task_response.json()["task"]["task_id"]
            second_claim = client.post(
                f"/agent/tasks/{second_task_id}/claim",
                headers=device_headers,
            )
            assert second_claim.status_code == 200

            second_issued_at = int(time.time())
            replay_payload = {
                **receipt_payload,
                "task_id": second_task_id,
                "step_id": "step-notepad-2",
                "issued_at": second_issued_at,
                "expires_at": second_issued_at + 120,
            }
            replay_signed_receipt = sign_receipt(replay_payload, private_key_pem)
            replay_response = client.post(
                f"/agent/tasks/{second_task_id}/steps/step-notepad-2/result",
                headers=device_headers,
                json={
                    "success": True,
                    "verified": True,
                    "receipt": replay_signed_receipt,
                    "error": None,
                    "retryable": False,
                },
            )
            assert replay_response.status_code == 422
    finally:
        agent_api.runtime = original_runtime
        agent_api.devices = original_devices
        if backend_path in sys.path:
            sys.path.remove(backend_path)
