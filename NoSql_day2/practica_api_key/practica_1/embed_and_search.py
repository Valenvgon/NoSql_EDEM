"""Primeros embeddings con Gemini API.

El programa indexa tres textos en memoria, genera el embedding de una consulta
y los ordena mediante similitud coseno.
"""

from __future__ import annotations

import argparse
import math
from typing import Sequence

from lab_utils import connect, embedding

MODEL_ID = "gemini-embedding-001"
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
    session,
    text: str,
    task_type: str,
) -> list[float]:
    """Solicita al modelo publicado por Google un vector para un único texto."""
    return embedding(session, text, task_type)[0]


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Genera embeddings y hace una búsqueda semántica mínima."
    )
    parser.add_argument(
        "--query",
        default=DEFAULT_QUERY,
        help="Consulta que se comparará con los documentos del ejercicio.",
    )
    return parser.parse_args()


def main() -> None:
    arguments = parse_arguments()
    session = connect()

    # Para recuperación semántica, corpus y consulta usan tipos de tarea distintos.
    indexed_documents = [
        {
            **document,
            "embedding": embed(
                session,
                document["text"],
                "RETRIEVAL_DOCUMENT",
            ),
        }
        for document in DOCUMENTS
    ]
    query_embedding = embed(
        session,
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
