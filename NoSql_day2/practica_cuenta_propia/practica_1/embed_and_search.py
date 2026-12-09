"""Primeros embeddings con Gemini Embedding en Vertex AI.

El programa indexa tres textos en memoria, genera el embedding de una consulta
y los ordena mediante similitud coseno. Usa Application Default Credentials
(ADC), creadas con ``gcloud auth application-default login``.
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path
from typing import Any, Sequence

import google.auth
from dotenv import load_dotenv
from google.auth.transport.requests import AuthorizedSession

load_dotenv(Path(__file__).with_name(".env"))

MODEL_ID = "gemini-embedding-001"
DEFAULT_LOCATION = "us-central1"
GOOGLE_CLOUD_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT")
OUTPUT_DIMENSIONALITY = 3072
DOCUMENTS = (
    {
        "title": "Cloud Storage",
        "text": "Cloud Storage conserva archivos, imágenes, vídeos y otros objetos.",
    },
    {
        "title": "Firestore",
        "text": "Cloud Firestore guarda datos de aplicación en colecciones y documentos JSON.",
    },
    {
        "title": "Bigtable",
        "text": "Cloud Bigtable almacena grandes volúmenes de datos de baja latencia en tablas de columnas anchas.",
    },
)
DEFAULT_QUERY = "¿Qué servicio de Google Cloud usaría para guardar imágenes y archivos?"


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    """Calcula similitud coseno sin depender de NumPy."""
    if len(left) != len(right):
        raise ValueError("Los embeddings deben tener la misma dimensionalidad.")

    numerator = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if not left_norm or not right_norm:
        raise ValueError("No se puede calcular el coseno de un vector nulo.")
    return numerator / (left_norm * right_norm)


def embed(
    session: AuthorizedSession,
    project_id: str,
    location: str,
    text: str,
    task_type: str,
) -> list[float]:
    """Solicita al modelo publicado por Google un vector para un único texto."""
    endpoint = (
        f"https://{location}-aiplatform.googleapis.com/v1/projects/{project_id}"
        f"/locations/{location}/publishers/google/models/{MODEL_ID}:predict"
    )
    payload = {
        "instances": [{"content": text, "task_type": task_type}],
        "parameters": {
            # Fallar de forma explícita es más didáctico que truncar el texto.
            "autoTruncate": False,
            "outputDimensionality": OUTPUT_DIMENSIONALITY,
        },
    }
    response = session.post(endpoint, json=payload, timeout=60)
    response.raise_for_status()
    body: dict[str, Any] = response.json()
    return body["predictions"][0]["embeddings"]["values"]


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Genera embeddings y hace una búsqueda semántica mínima."
    )
    parser.add_argument(
        "--query",
        default=DEFAULT_QUERY,
        help="Consulta que se comparará con los documentos del ejercicio.",
    )
    parser.add_argument(
        "--location",
        default=os.getenv("GOOGLE_CLOUD_LOCATION", DEFAULT_LOCATION),
        help=f"Región de Vertex AI (por defecto: {DEFAULT_LOCATION}).",
    )
    return parser.parse_args()


def main() -> None:
    arguments = parse_arguments()
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
    if not project_id:
        sys.exit("Define GOOGLE_CLOUD_PROJECT con el ID de tu proyecto de Google Cloud.")

    credentials, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    session = AuthorizedSession(credentials)

    # Para recuperación semántica, corpus y consulta usan tipos de tarea distintos.
    indexed_documents = [
        {
            **document,
            "embedding": embed(
                session,
                project_id,
                arguments.location,
                document["text"],
                "RETRIEVAL_DOCUMENT",
            ),
        }
        for document in DOCUMENTS
    ]
    query_embedding = embed(
        session,
        project_id,
        arguments.location,
        arguments.query,
        "RETRIEVAL_QUERY",
    )

    results = sorted(
        (
            (cosine_similarity(query_embedding, document["embedding"]), document)
            for document in indexed_documents
        ),
        reverse=True,
        key=lambda result: result[0],
    )

    print(f"Consulta: {arguments.query}\n")
    print(f"Modelo: {MODEL_ID} | dimensiones: {OUTPUT_DIMENSIONALITY}\n")
    print("Resultados ordenados por similitud coseno:")
    for score, document in results:
        print(f"- {score:.4f}  {document['title']}: {document['text']}")


if __name__ == "__main__":
    main()
