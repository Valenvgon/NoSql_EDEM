"""Consultas: conversaciones de un usuario, mensajes y consumo diario."""
import argparse
import hashlib
import os
from pathlib import Path

from dotenv import load_dotenv
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
if not project_id:
    raise RuntimeError("Configura GOOGLE_CLOUD_PROJECT en .env")

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--email", required=True)
args = parser.parse_args()
db = firestore.Client(project=project_id, database="rag-lab")
user_id = hashlib.sha256(args.email.strip().lower().encode()).hexdigest()
query = db.collection("conversations").where(filter=FieldFilter("user_id", "==", user_id)).order_by("last_activity_at", direction="DESCENDING").limit(10)
for conversation in query.stream():
    print("\nCONVERSACIÓN", conversation.id, conversation.to_dict())
    for message in conversation.reference.collection("messages").order_by("created_at").stream():
        print("  MENSAJE", message.to_dict())
print("\nCONSUMO DIARIO")
for usage in db.collection("usage_daily").order_by("date", direction="DESCENDING").limit(20).stream():
    print(usage.id, usage.to_dict())
