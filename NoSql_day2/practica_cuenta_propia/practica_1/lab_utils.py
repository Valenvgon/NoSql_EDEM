"""Herramientas compartidas por los pasos del laboratorio."""

import math
import os
import re
from pathlib import Path

from dotenv import load_dotenv
import google.auth
from google.auth.transport.requests import AuthorizedSession

load_dotenv(Path(__file__).with_name(".env"))

MODEL = "gemini-embedding-001"
DIMENSIONS = 3072
TEXT = (
    "Cloud Storage guarda imágenes y archivos. "
    "Firestore almacena documentos de aplicaciones. "
    "Bigtable gestiona grandes cantidades de datos."
)


def visual_tokens(text):
    """Separación visual por palabras y signos, NO el tokenizador de Gemini."""
    return list(re.finditer(r"\w+|[^\w\s]", text, flags=re.UNICODE))


def chunks(text, size=8, overlap=2):
    """Agrupa unidades visuales y conserva el texto original de cada fragmento."""
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("El tamaño debe ser positivo y 0 <= solapamiento < tamaño.")
    tokens = visual_tokens(text)
    result = []
    for start in range(0, len(tokens), size - overlap):
        end = min(start + size, len(tokens))
        result.append((start, end, text[tokens[start].start():tokens[end - 1].end()]))
        if end == len(tokens):
            break
    return result


def connect():
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    if not project:
        raise SystemExit("Configura GOOGLE_CLOUD_PROJECT en .env o en el entorno.")
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    return AuthorizedSession(credentials), project, location


def request_embedding(session, project, location, text, task_type="RETRIEVAL_DOCUMENT"):
    """Una petición por texto; devuelve la respuesta HTTP completa de Vertex AI."""
    url = (f"https://{location}-aiplatform.googleapis.com/v1/projects/{project}"
           f"/locations/{location}/publishers/google/models/{MODEL}:predict")
    response = session.post(url, json={
        "instances": [{"content": text, "task_type": task_type}],
        "parameters": {"autoTruncate": False, "outputDimensionality": DIMENSIONS},
    }, timeout=60)
    response.raise_for_status()
    return response


def embedding(session, project, location, text, task_type="RETRIEVAL_DOCUMENT"):
    """Devuelve el vector y estadísticas para las comparaciones de la práctica."""
    response = request_embedding(session, project, location, text, task_type)
    data = response.json()["predictions"][0]["embeddings"]
    return data["values"], data.get("statistics", {})


def cosine_details(left, right):
    if len(left) != len(right) or not left:
        raise ValueError("Los vectores deben ser no vacíos y tener la misma dimensión.")
    dot = sum(a * b for a, b in zip(left, right))
    norm_left = math.sqrt(sum(x * x for x in left))
    norm_right = math.sqrt(sum(x * x for x in right))
    if not norm_left or not norm_right:
        raise ValueError("El coseno de un vector nulo no está definido.")
    cosine = max(-1.0, min(1.0, dot / (norm_left * norm_right)))
    return dot, norm_left, norm_right, cosine, math.degrees(math.acos(cosine))
