"""Herramientas compartidas por los pasos del laboratorio."""

import json
import math
import os
import re
from pathlib import Path

from dotenv import load_dotenv
import requests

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
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or key == "PEGA_AQUI_TU_API_KEY":
        raise SystemExit("Configura GEMINI_API_KEY en practica_1/.env o en el entorno.")
    session = requests.Session()
    session.headers.update({"x-goog-api-key": key})
    return session


def request_embedding(session, text, task_type="RETRIEVAL_DOCUMENT"):
    """Una petición por texto; devuelve la respuesta HTTP original de Gemini API."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:embedContent"
    response = session.post(url, json={
        "model": f"models/{MODEL}",
        "content": {"parts": [{"text": text}]},
        "taskType": task_type,
        "outputDimensionality": DIMENSIONS,
    }, timeout=60)
    try:
        response.raise_for_status()
    except requests.HTTPError:
        try:
            detail = response.json().get("error", {})
            detail = json.dumps(detail, ensure_ascii=False, indent=2)
        except (ValueError, AttributeError, TypeError):
            detail = "La API no proporcionó un error JSON legible."
        # La clave se envía en una cabecera; tampoco la mostramos si aparece en el error.
        key = session.headers.get("x-goog-api-key", "")
        if key:
            detail = detail.replace(key, "[API_KEY_OCULTA]")
        raise requests.HTTPError(
            f"Gemini API ha devuelto HTTP {response.status_code}. Detalle de Google:\n{detail}",
            response=response,
        ) from None
    return response


def embedding(session, text, task_type="RETRIEVAL_DOCUMENT"):
    """Devuelve el vector y estadísticas para las comparaciones de la práctica."""
    response = request_embedding(session, text, task_type)
    data = response.json()["embedding"]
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
