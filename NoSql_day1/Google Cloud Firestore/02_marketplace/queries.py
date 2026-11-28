"""Consultas de catálogo, pedidos por comprador y reparto en curso."""
import argparse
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
parser.add_argument("--category", required=True)
parser.add_argument("--email", required=True)
args = parser.parse_args()
db = firestore.Client(project=project_id, database="marketplace-lab")
queries = {
    "PRODUCTOS ACTIVOS POR PRECIO": db.collection("products").where(filter=FieldFilter("active", "==", True)).where(filter=FieldFilter("category", "==", args.category)).order_by("price_cents"),
    "PEDIDOS DEL COMPRADOR": db.collection("orders").where(filter=FieldFilter("buyer_email", "==", args.email.lower())).order_by("created_at", direction="DESCENDING"),
    "REPARTOS EN CURSO": db.collection("orders").where(filter=FieldFilter("status", "==", "DISPATCHED")).order_by("updated_at"),
}
for title, query in queries.items():
    print(f"\n{title}")
    for doc in query.limit(20).stream():
        print(doc.id, doc.to_dict())
