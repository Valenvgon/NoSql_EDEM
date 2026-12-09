"""Embeddings independientes de imágenes y textos en un espacio multimodal."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image

ROOT = Path(__file__).resolve().parent
MODEL = "gemini-embedding-2"
DIMENSIONS = 768
FORMATS = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}
EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
MAX_BYTES = 8 * 1024 * 1024  # Límite local del laboratorio, no límite de la API.


def conectar():
    load_dotenv(ROOT / ".env")
    project = os.getenv("GOOGLE_CLOUD_PROJECT", "").strip()
    location = os.getenv("EMBEDDING_LOCATION", "eu").strip().lower()
    if not project or project == "ID_DE_TU_PROYECTO":
        raise ValueError("Configura GOOGLE_CLOUD_PROJECT con el ID real en practica_3/.env.")
    if location not in {"eu", "us", "global"}:
        raise ValueError("Gemini Embedding 2 utiliza EMBEDDING_LOCATION=eu, us o global; para clase usa eu.")
    return genai.Client(vertexai=True, project=project, location=location,
                        http_options=types.HttpOptions(api_version="v1"))


def leer_textos(ruta: Path) -> list[str]:
    data = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data or any(not isinstance(x, str) or not x.strip() for x in data):
        raise ValueError("El archivo de textos debe contener una lista JSON no vacía de frases.")
    return [text.strip() for text in data]


def leer_imagen(ruta: Path) -> tuple[bytes, str]:
    """Valida el contenido de la imagen y obtiene su MIME real."""
    if not ruta.is_file() or ruta.suffix.lower() not in EXTENSIONS:
        raise ValueError(f"Imagen no encontrada o extensión no soportada: {ruta}")
    if ruta.stat().st_size > MAX_BYTES:
        raise ValueError(f"{ruta.name} supera el límite local de 8 MB de esta práctica.")
    content = ruta.read_bytes()
    try:
        with Image.open(ruta) as image:
            mime = FORMATS.get(image.format)
            if not mime or max(image.size) > 16384:
                raise ValueError(f"Formato o dimensiones no admitidas: {ruta.name}")
            image.verify()
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError(f"No se puede leer la imagen {ruta.name}: {exc}") from exc
    return content, mime


def vectorizar(client, parts) -> list[float]:
    """Una petición genera el embedding de un elemento, imagen o texto."""
    response = client.models.embed_content(
        model=MODEL,
        contents=[types.Content(parts=parts)],
        config=types.EmbedContentConfig(output_dimensionality=DIMENSIONS),
    )
    if not response.embeddings or not response.embeddings[0].values:
        raise ValueError("El modelo no devolvió ningún vector.")
    embedding = response.embeddings[0]
    statistics = getattr(embedding, "statistics", None)
    if statistics and getattr(statistics, "truncated", False):
        raise ValueError("El modelo indicó que la entrada se ha truncado; utiliza un texto más corto.")
    values = np.asarray(embedding.values, dtype=float)
    if values.shape != (DIMENSIONS,) or not np.isfinite(values).all() or not np.linalg.norm(values):
        raise ValueError("El vector recibido tiene dimensión incorrecta o valores no válidos.")
    return values.tolist()


def vector_texto(client, texto: str, consulta: bool = False) -> list[float]:
    if not texto.strip():
        raise ValueError("El texto no puede estar vacío.")
    # Gemini Embedding 2 acepta instrucciones en el texto, no task_type.
    content = (f"task: search result | query: {texto}" if consulta
               else f"title: none | text: {texto}")
    return vectorizar(client, [types.Part.from_text(text=content)])


def vector_imagen(client, ruta: Path) -> tuple[list[float], str]:
    content, mime = leer_imagen(ruta)
    # Solo se envían los bytes: ni el nombre ni una descripción de la imagen.
    part = types.Part.from_bytes(data=content, mime_type=mime)
    return vectorizar(client, [part]), hashlib.sha256(content).hexdigest()


def crear_indice(client, textos: list[str], imagenes: list[Path], destino: Path | None = None) -> Path:
    """Crea un índice local nuevo; los documentos no requieren consulta a BigQuery."""
    if not textos or not imagenes or any(not isinstance(t, str) or not t.strip() for t in textos):
        raise ValueError("Se necesita al menos un texto no vacío y una imagen.")
    # Valida primero todos los archivos para no facturar peticiones si falta alguno.
    for path in imagenes:
        leer_imagen(path)
    base = destino or ROOT / "resultados"
    base.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="indice_", dir=base)).resolve()
    print(f"Resultados de esta ejecución: {run}")
    records = []
    for i, texto in enumerate(textos, 1):
        vector = vector_texto(client, texto)
        records.append({"tipo": "texto", "contenido": texto, "vector": vector})
        print(f"Texto {i}/{len(textos)} indexado: {texto}")
    for i, path in enumerate(imagenes, 1):
        vector, digest = vector_imagen(client, path)
        records.append({"tipo": "imagen", "ruta": str(path.resolve()), "sha256": digest, "vector": vector})
        print(f"Imagen {i}/{len(imagenes)} indexada: {path.name}")
    index = {"modelo": MODEL, "dimensiones": DIMENSIONS, "elementos": records}
    output = run / "indice.json"
    with output.open("x", encoding="utf-8") as file:
        json.dump(index, file, ensure_ascii=False, indent=2, allow_nan=False)
    print(f"Índice guardado: {output}")
    return output


def cargar_indice(ruta: Path) -> dict:
    data = json.loads(ruta.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or data.get("modelo") != MODEL
            or data.get("dimensiones") != DIMENSIONS or not isinstance(data.get("elementos"), list)
            or not data["elementos"]):
        raise ValueError("Índice no compatible: se requiere el mismo modelo y 768 dimensiones.")
    for item in data["elementos"]:
        if not isinstance(item, dict) or item.get("tipo") not in {"imagen", "texto"}:
            raise ValueError("El índice contiene un elemento desconocido.")
        vector = np.asarray(item.get("vector"), dtype=float)
        if vector.shape != (DIMENSIONS,) or not np.isfinite(vector).all() or not np.linalg.norm(vector):
            raise ValueError("El índice contiene un vector inválido.")
        if item["tipo"] == "imagen" and (not isinstance(item.get("ruta"), str) or not item.get("sha256")):
            raise ValueError("El índice contiene una imagen sin ruta o huella.")
        if item["tipo"] == "texto" and not isinstance(item.get("contenido"), str):
            raise ValueError("El índice contiene un texto inválido.")
    return data


def buscar(indice: dict, query: list[float], top_k: int = 5) -> list[dict]:
    """Ordena texto e imagen por similitud coseno descendente."""
    if top_k < 1:
        raise ValueError("top_k debe ser mayor que cero.")
    vector = np.asarray(query, dtype=float)
    if vector.shape != (DIMENSIONS,) or not np.isfinite(vector).all() or not np.linalg.norm(vector):
        raise ValueError("La pregunta debe tener un vector válido de 768 dimensiones.")
    matrix = np.asarray([item["vector"] for item in indice["elementos"]], dtype=float)
    scores = (matrix @ vector) / (np.linalg.norm(matrix, axis=1) * np.linalg.norm(vector))
    scores = np.clip(scores, -1.0, 1.0)
    return [{**indice["elementos"][i], "similitud": float(scores[i]), "distancia": float(1 - scores[i])}
            for i in np.argsort(-scores, kind="stable")[:top_k]]


def estado_imagen(item: dict) -> str:
    """Detecta si el archivo mostrado aún coincide con el que se indexó."""
    try:
        current = Path(item["ruta"]).read_bytes()
    except OSError:
        return "no disponible"
    return "original" if hashlib.sha256(current).hexdigest() == item["sha256"] else "modificada"
