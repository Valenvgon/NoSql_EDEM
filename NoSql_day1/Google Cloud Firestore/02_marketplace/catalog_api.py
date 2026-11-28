"""API de catálogo. Ejecutar desde la raíz de Google Cloud Firestore."""
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google.cloud import firestore
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
if not project_id:
    raise RuntimeError("Configura GOOGLE_CLOUD_PROJECT en .env")
db = firestore.Client(project=project_id, database="marketplace-lab")

app = FastAPI(title="Marketplace: catálogo")


class Product(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    seller: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=100)
    price_cents: int = Field(ge=1)
    stock: int = Field(ge=0)


class Stock(BaseModel):
    stock: int = Field(ge=0)


class Status(BaseModel):
    active: bool


@app.post("/products", status_code=201)
def create_product(product: Product):
    ref = db.collection("products").document()
    ref.set({**product.model_dump(), "active": True, "created_at": firestore.SERVER_TIMESTAMP})
    return {"id": ref.id, **product.model_dump(), "active": True}


@app.get("/products")
def list_products():
    return [{"id": doc.id, **doc.to_dict()} for doc in db.collection("products").stream()]


@app.get("/products/{product_id}")
def get_product(product_id: str):
    doc = db.collection("products").document(product_id).get()
    if not doc.exists:
        raise HTTPException(404, "Producto no encontrado")
    return {"id": doc.id, **doc.to_dict()}


def update_product(product_id, data):
    ref = db.collection("products").document(product_id)
    # update falla si el documento no existe, sin crearlo accidentalmente.
    from google.api_core.exceptions import NotFound
    try:
        ref.update(data)
    except NotFound:
        raise HTTPException(404, "Producto no encontrado")
    return {"id": product_id, **data}


@app.patch("/products/{product_id}/stock")
def update_stock(product_id: str, body: Stock):
    return update_product(product_id, body.model_dump())


@app.patch("/products/{product_id}/status")
def update_status(product_id: str, body: Status):
    return update_product(product_id, body.model_dump())
