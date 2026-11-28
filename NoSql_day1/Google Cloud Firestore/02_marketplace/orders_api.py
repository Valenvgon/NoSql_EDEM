"""API de compras y reparto con transacciones Firestore."""
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google.cloud import firestore
from pydantic import BaseModel, EmailStr, Field

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
if not project_id:
    raise RuntimeError("Configura GOOGLE_CLOUD_PROJECT en .env")
db = firestore.Client(project=project_id, database="marketplace-lab")

app = FastAPI(title="Marketplace: pedidos")


class OrderInput(BaseModel):
    product_id: str = Field(min_length=1)
    buyer_email: EmailStr
    quantity: int = Field(ge=1, le=100)


@app.post("/orders", status_code=201)
def create_order(body: OrderInput):
    product_ref = db.collection("products").document(body.product_id)
    order_ref = db.collection("orders").document()
    event_ref = order_ref.collection("events").document()

    @firestore.transactional
    def purchase(transaction):
        snapshot = product_ref.get(transaction=transaction)
        if not snapshot.exists:
            raise HTTPException(404, "Producto no encontrado")
        product = snapshot.to_dict()
        if not product["active"] or product["stock"] < body.quantity:
            raise HTTPException(409, "Producto inactivo o stock insuficiente")
        order = {"product_id": body.product_id, "product_snapshot": {"name": product["name"], "price_cents": product["price_cents"]}, "buyer_email": str(body.buyer_email).lower(), "quantity": body.quantity, "total_cents": product["price_cents"] * body.quantity, "status": "CREATED", "created_at": firestore.SERVER_TIMESTAMP, "updated_at": firestore.SERVER_TIMESTAMP}
        transaction.update(product_ref, {"stock": product["stock"] - body.quantity})
        transaction.set(order_ref, order)
        transaction.set(event_ref, {"previous_status": None, "new_status": "CREATED", "created_at": firestore.SERVER_TIMESTAMP})
    purchase(db.transaction())
    return {"id": order_ref.id, "status": "CREATED"}


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    ref = db.collection("orders").document(order_id)
    doc = ref.get()
    if not doc.exists:
        raise HTTPException(404, "Pedido no encontrado")
    return {"id": doc.id, **doc.to_dict(), "events": [event.to_dict() for event in ref.collection("events").order_by("created_at").stream()]}


TRANSITIONS = {
    "dispatch": ({"CREATED"}, "DISPATCHED", False),
    "deliver": ({"DISPATCHED"}, "DELIVERED", False),
    "cancel": ({"CREATED", "DISPATCHED"}, "CANCELLED", True),
    "return-request": ({"DELIVERED"}, "RETURN_REQUESTED", False),
    "return-complete": ({"RETURN_REQUESTED"}, "RETURNED", True),
}


@app.post("/orders/{order_id}/{action}")
def transition_order(order_id: str, action: str):
    if action not in TRANSITIONS:
        raise HTTPException(404, "Acción desconocida")
    allowed, new_status, restock = TRANSITIONS[action]
    order_ref = db.collection("orders").document(order_id)
    event_ref = order_ref.collection("events").document()

    @firestore.transactional
    def change(transaction):
        doc = order_ref.get(transaction=transaction)
        if not doc.exists:
            raise HTTPException(404, "Pedido no encontrado")
        order = doc.to_dict()
        if order["status"] not in allowed:
            raise HTTPException(409, f"No se puede aplicar {action} desde {order['status']}")
        if restock:
            product_ref = db.collection("products").document(order["product_id"])
            product = product_ref.get(transaction=transaction)
            if not product.exists:
                raise HTTPException(409, "No se puede reponer: el producto no existe")
            transaction.update(product_ref, {"stock": product.to_dict()["stock"] + order["quantity"]})
        transaction.update(order_ref, {"status": new_status, "updated_at": firestore.SERVER_TIMESTAMP})
        transaction.set(event_ref, {"previous_status": order["status"], "new_status": new_status, "created_at": firestore.SERVER_TIMESTAMP})
    change(db.transaction())
    return {"id": order_id, "status": new_status}
