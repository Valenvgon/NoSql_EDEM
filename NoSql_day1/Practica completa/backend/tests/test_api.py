from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_service


class FakeFirestoreService:
    """Sustituto en memoria: las pruebas nunca contactan Google Cloud."""

    def __init__(self) -> None:
        self.messages: dict[str, dict] = {}
        self.next_id = 1

    def create(self, message: dict) -> dict:
        message_id = f"message-{self.next_id}"
        self.next_id += 1
        document = {
            "id": message_id,
            **message,
            "created_at": "2026-01-01T10:00:00+00:00",
            "updated_at": "2026-01-01T10:00:00+00:00",
        }
        self.messages[message_id] = document
        return deepcopy(document)

    def list(self, category: str | None, limit: int) -> list[dict]:
        documents = list(self.messages.values())
        if category:
            documents = [document for document in documents if document["category"] == category]
        return [deepcopy(document) for document in documents[:limit]]

    def get(self, message_id: str) -> dict | None:
        document = self.messages.get(message_id)
        return deepcopy(document) if document else None

    def update(self, message_id: str, changes: dict) -> dict | None:
        if message_id not in self.messages:
            return None
        self.messages[message_id].update(changes)
        self.messages[message_id]["updated_at"] = "2026-01-01T11:00:00+00:00"
        return deepcopy(self.messages[message_id])

    def delete(self, message_id: str) -> bool:
        if message_id not in self.messages:
            return False
        del self.messages[message_id]
        return True


@pytest.fixture
def client():
    service = FakeFirestoreService()
    app.dependency_overrides[get_service] = lambda: service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def payload() -> dict:
    return {
        "student_name": "Valentin",
        "message": "Learning NoSQL with Google Cloud!",
        "category": "Cloud",
        "rating": 5,
    }


def test_health(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "ok"


def test_create_and_get_message(client: TestClient) -> None:
    created = client.post("/messages", json=payload())
    assert created.status_code == 201
    message_id = created.json()["id"]

    fetched = client.get(f"/messages/{message_id}")
    assert fetched.status_code == 200
    assert fetched.json()["message"] == payload()["message"]


def test_list_filter_update_and_delete(client: TestClient) -> None:
    cloud_id = client.post("/messages", json=payload()).json()["id"]
    client.post("/messages", json={**payload(), "category": "AI", "message": "Modelo flexible"})

    filtered = client.get("/messages?category=AI&limit=1")
    assert filtered.status_code == 200
    assert filtered.json()["messages"][0]["category"] == "AI"

    updated = client.patch(f"/messages/{cloud_id}", json={"rating": 3})
    assert updated.status_code == 200
    assert updated.json()["rating"] == 3

    assert client.delete(f"/messages/{cloud_id}").status_code == 204


def test_missing_message_returns_404(client: TestClient) -> None:
    response = client.get("/messages/does-not-exist")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "message_not_found"


@pytest.mark.parametrize(
    "invalid_payload",
    [
        {**payload(), "message": ""},
        {**payload(), "rating": 6},
        {**payload(), "category": "Databases"},
        {**payload(), "message": "x" * 301},
    ],
)
def test_invalid_payload_returns_422(client: TestClient, invalid_payload: dict) -> None:
    response = client.post("/messages", json=invalid_payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_empty_or_null_update_returns_422(client: TestClient) -> None:
    message_id = client.post("/messages", json=payload()).json()["id"]
    assert client.patch(f"/messages/{message_id}", json={}).status_code == 422
    assert client.patch(f"/messages/{message_id}", json={"message": None}).status_code == 422
