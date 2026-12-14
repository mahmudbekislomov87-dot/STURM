from fastapi.testclient import TestClient

from app.main import app
from app.services import ai_gateway


client = TestClient(app)


def test_provider_list_never_exposes_api_keys(monkeypatch):
    monkeypatch.setattr(
        ai_gateway,
        "get_providers",
        lambda db=None: [
            ai_gateway.ProviderConfig(
                name="test-provider",
                base_url="https://example.test/v1",
                api_key="super-secret",
                model="test-model",
            )
        ],
    )

    response = client.get("/api/v1/ai/providers")

    assert response.status_code == 200
    body = response.json()
    assert body["providers"][0]["name"] == "test-provider"
    assert "api_key" not in body["providers"][0]
    assert "super-secret" not in response.text


def test_chat_returns_service_unavailable_without_provider(monkeypatch):
    monkeypatch.setattr(ai_gateway, "get_providers", lambda db=None: [])

    response = client.post(
        "/api/v1/ai/chat",
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )

    assert response.status_code == 503
    assert "No AI providers are configured" in response.json()["detail"]
