import pytest
from uuid import uuid4
from fastapi.testclient import TestClient

from app.main import app
from app.api.routes import tasks as task_routes


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_employee_template_catalog_contains_ten_roles(client):
    response = client.get("/api/v1/employees/templates")

    assert response.status_code == 200
    assert len(response.json()) == 10


def test_workflow_creates_a_task_without_an_ai_provider(client):
    workflow_response = client.post(
        "/api/v1/workflows",
        json={
            "name": "Test task workflow",
            "description": "A deterministic workflow test",
            "steps": [
                {
                    "action": "create_task",
                    "title": "Workflow-generated task",
                    "description": "Created without calling an AI provider",
                    "priority": "normal",
                }
            ],
        },
    )
    assert workflow_response.status_code == 201

    run_response = client.post(
        f"/api/v1/workflows/{workflow_response.json()['id']}/run"
    )

    assert run_response.status_code == 200
    assert run_response.json()["status"] == "completed"
    assert len(run_response.json()["output"]["created_task_ids"]) == 1


def test_employee_output_waits_for_human_approval(monkeypatch, client):
    async def fake_chat_completion(**kwargs):
        return {"message": {"content": "A reviewed draft result."}}

    monkeypatch.setattr(task_routes, "chat_completion", fake_chat_completion)

    employee_response = client.post(
        "/api/v1/employees",
        json={
            "name": "Approval Test Employee",
            "role": "Research",
            "instructions": "Prepare a concise research draft.",
            "requires_approval": True,
        },
    )
    assert employee_response.status_code == 201
    employee_id = employee_response.json()["id"]

    task_response = client.post(
        "/api/v1/tasks",
        json={
            "title": "Prepare a short research brief",
            "description": "Summarize the provided topic.",
            "employee_id": employee_id,
        },
    )
    assert task_response.status_code == 201
    task_id = task_response.json()["id"]

    run_response = client.post(f"/api/v1/tasks/{task_id}/run")
    assert run_response.status_code == 200
    assert run_response.json()["status"] == "awaiting_approval"

    approval_list = client.get("/api/v1/approvals")
    approval = next(item for item in approval_list.json() if item["task_id"] == task_id)
    decision_response = client.post(
        f"/api/v1/approvals/{approval['id']}/decision",
        json={"decision": "approved", "note": "Reviewed."},
    )

    assert decision_response.status_code == 200
    assert decision_response.json()["status"] == "approved"

    tasks = client.get("/api/v1/tasks").json()
    reviewed_task = next(item for item in tasks if item["id"] == task_id)
    assert reviewed_task["status"] == "completed"
    assert reviewed_task["result"] == "A reviewed draft result."


def test_provider_credentials_are_encrypted_and_not_returned(client):
    from app.core.security import decrypt_secret
    from app.db.models import ProviderCredential
    from app.db.session import SessionLocal

    secret = "sturm-test-secret-key"
    provider_name = f"workspace-test-{uuid4().hex[:8]}"
    response = client.post(
        "/api/v1/ai/providers",
        json={
            "name": provider_name,
            "base_url": "https://example.test/v1",
            "api_key": secret,
            "model": "test-model",
            "enabled": True,
            "is_default": True,
        },
    )

    assert response.status_code == 201
    assert "api_key" not in response.json()
    provider_id = response.json()["id"]

    with SessionLocal() as db:
        record = db.get(ProviderCredential, provider_id)
        assert record is not None
        assert record.api_key_encrypted != secret
        assert decrypt_secret(record.api_key_encrypted) == secret

    list_response = client.get("/api/v1/ai/providers")
    listed = next(item for item in list_response.json()["providers"] if item["id"] == provider_id)
    assert "api_key" not in listed
