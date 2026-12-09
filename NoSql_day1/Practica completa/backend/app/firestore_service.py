"""Small, explicit Firestore access layer for the lab.

Keeping Firestore calls here lets route handlers stay easy to read and lets the
tests replace this object without requiring a Google Cloud project.
"""

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter


class FirestoreService:
    def __init__(self, collection_name: str) -> None:
        # Uses Application Default Credentials in Cloud Run or gcloud ADC locally.
        # FIRESTORE_EMULATOR_HOST is picked up automatically by this client.
        self.client = firestore.Client()
        self.collection = self.client.collection(collection_name)

    @staticmethod
    def _timestamp_to_iso(value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.isoformat()
        return str(value)

    def _serialize(self, snapshot: Any) -> dict[str, Any] | None:
        if not snapshot.exists:
            return None
        data = snapshot.to_dict() or {}
        return {
            "id": snapshot.id,
            "student_name": data.get("student_name", ""),
            "message": data.get("message", ""),
            "category": data.get("category", "Other"),
            "rating": data.get("rating", 0),
            "created_at": self._timestamp_to_iso(data.get("created_at")),
            "updated_at": self._timestamp_to_iso(data.get("updated_at")),
        }

    def create(self, message: Mapping[str, Any]) -> dict[str, Any] | None:
        document = self.collection.document()
        document.set({
            **dict(message),
            "created_at": firestore.SERVER_TIMESTAMP,
            "updated_at": firestore.SERVER_TIMESTAMP,
        })
        return self.get(document.id)

    def list(self, category: str | None, limit: int) -> list[dict[str, Any]]:
        query = self.collection
        if category:
            query = query.where(filter=FieldFilter("category", "==", category))
        query = query.order_by("created_at", direction=firestore.Query.DESCENDING).limit(limit)
        return [serialized for snapshot in query.stream() if (serialized := self._serialize(snapshot))]

    def get(self, message_id: str) -> dict[str, Any] | None:
        return self._serialize(self.collection.document(message_id).get())

    def update(self, message_id: str, changes: Mapping[str, Any]) -> dict[str, Any] | None:
        document = self.collection.document(message_id)
        if not document.get().exists:
            return None
        document.update({**dict(changes), "updated_at": firestore.SERVER_TIMESTAMP})
        return self.get(message_id)

    def delete(self, message_id: str) -> bool:
        document = self.collection.document(message_id)
        if not document.get().exists:
            return False
        document.delete()
        return True
