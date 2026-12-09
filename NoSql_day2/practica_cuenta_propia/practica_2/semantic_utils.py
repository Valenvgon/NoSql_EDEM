"""Funciones para generar y visualizar similitud semántica con Vertex AI."""

import json
import os
import tempfile
from pathlib import Path

import google.auth
import numpy as np
import plotly.graph_objects as go
from dotenv import load_dotenv
from google.auth.transport.requests import AuthorizedSession

BASE_DIR = Path(__file__).resolve().parent
MODEL = "gemini-embedding-001"
DIMENSIONS = 3072


def generar_embeddings(textos):
    """Una petición por texto. Guarda cada respuesta completa en una carpeta nueva."""
    if not textos or any(not isinstance(text, str) or not text.strip() for text in textos):
        raise ValueError("Introduce al menos un texto no vacío.")
    load_dotenv(BASE_DIR / ".env")
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    if not project:
        raise ValueError("Configura GOOGLE_CLOUD_PROJECT en practica_2/.env o en el entorno.")
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    session = AuthorizedSession(credentials)
    url = (f"https://{location}-aiplatform.googleapis.com/v1/projects/{project}"
           f"/locations/{location}/publishers/google/models/{MODEL}:predict")
    output_base = BASE_DIR / "resultados"
    output_base.mkdir(exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="ejecucion_", dir=output_base))
    print(f"Se guardarán las respuestas en: {output}")
    # El índice del archivo identifica el texto de entrada sin modificar la respuesta.
    (output / "textos.json").write_text(json.dumps(textos, ensure_ascii=False, indent=2), encoding="utf-8")
    vectors = []
    for index, text in enumerate(textos, 1):
        response = session.post(url, json={
            "instances": [{"content": text, "task_type": "SEMANTIC_SIMILARITY"}],
            "parameters": {"autoTruncate": False, "outputDimensionality": DIMENSIONS},
        }, timeout=60)
        response.raise_for_status()
        (output / f"respuesta_{index:03d}.json").write_bytes(response.content)
        data = response.json()["predictions"][0]["embeddings"]
        vectors.append(data["values"])
        count = data.get("statistics", {}).get("token_count", "no disponible")
        print(f"{index}/{len(textos)}: {text!r} | tokens: {count}")
    matrix = np.asarray(vectors, dtype=float)
    if matrix.ndim != 2 or matrix.shape != (len(textos), DIMENSIONS) or not np.isfinite(matrix).all():
        raise ValueError("La respuesta contiene vectores con dimensiones o valores no válidos.")
    return matrix, output


def matriz_similitud(embeddings):
    """Normaliza vectores y calcula el coseno entre cada pareja con NumPy."""
    vectors = np.asarray(embeddings, dtype=float)
    if vectors.ndim != 2 or not vectors.size or not np.isfinite(vectors).all():
        raise ValueError("Se necesita una matriz numérica bidimensional no vacía y finita.")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if np.any(norms == 0):
        raise ValueError("La similitud coseno no está definida para vectores nulos.")
    normalized = vectors / norms
    return np.clip(normalized @ normalized.T, -1.0, 1.0)


def mostrar_matriz(textos, scores, escala="relativa"):
    """Mapa de calor con escala relativa o fija, sin modificar las puntuaciones."""
    scores = np.asarray(scores, dtype=float)
    if scores.shape != (len(textos), len(textos)):
        raise ValueError("La matriz debe tener una fila y una columna por texto.")
    if not len(textos) or not np.isfinite(scores).all():
        raise ValueError("La matriz debe contener puntuaciones finitas.")
    if escala not in ("relativa", "fija"):
        raise ValueError("La escala debe ser 'relativa' o 'fija'.")
    # La diagonal, siempre cercana a 1, no debe ocultar diferencias entre textos.
    off_diagonal = scores[~np.eye(len(textos), dtype=bool)]
    if escala == "relativa" and len(off_diagonal) and np.ptp(off_diagonal) > 1e-12:
        lower, upper = float(off_diagonal.min()), float(off_diagonal.max())
        scale_label = f"Relativa: {lower:.3f} a {upper:.3f}<br>(sin diagonal)"
    else:
        lower, upper = -1.0, 1.0
        scale_label = "Fija: -1 a 1"
    labels = [f"{i + 1}. {text if len(text) <= 23 else text[:20] + '…'}" for i, text in enumerate(textos)]
    hover = [[f"{a}<br>↔ {b}" for b in textos] for a in textos]
    figure = go.Figure(data=go.Heatmap(
        z=scores, x=labels, y=labels, text=np.round(scores, 2), texttemplate="%{text:.2f}",
        customdata=hover, hovertemplate="%{customdata}<br>Similitud: %{z:.4f}<extra></extra>",
        colorscale=[[0, "#632941"], [0.5, "#1c344b"], [1, "#3183d0"]],
        zmin=lower, zmax=upper, colorbar={"title": scale_label}, xgap=2, ygap=2,
    ))
    figure.update_layout(
        title="Matriz de similitud semántica · Gemini Embedding",
        template="plotly_dark", width=850, height=700,
        xaxis_title="Texto", yaxis_title="Texto", margin={"l": 180, "b": 180, "t": 85, "r": 80},
    )
    figure.update_xaxes(side="top", tickangle=-35)
    figure.update_yaxes(autorange="reversed")
    return figure
