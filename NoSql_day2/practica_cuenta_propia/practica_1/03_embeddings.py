"""Muestra unidades visuales, chunks y embeddings generados por Vertex AI."""

import argparse
import json
import tempfile
from pathlib import Path

from lab_utils import TEXT, chunks, connect, request_embedding, visual_tokens


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--texto", default=TEXT)
    parser.add_argument("--tamano", type=int, default=8, help="Unidades visuales por chunk")
    parser.add_argument("--solapamiento", type=int, default=2)
    parser.add_argument(
        "--ver", choices=("tokens", "chunks", "embeddings", "todo"), default="embeddings",
        help="Elige qué mostrar (por defecto: embeddings). Tokens y chunks no llaman a Vertex AI.",
    )
    parser.add_argument("--completo", action="store_true", help="Muestra todas las dimensiones de cada vector")
    parser.add_argument(
        "--salida", type=Path, default=Path(__file__).parent / "resultados_embeddings",
        help="Carpeta donde se crea un directorio nuevo por ejecución con las respuestas JSON",
    )
    args = parser.parse_args()

    try:
        parts = chunks(args.texto, args.tamano, args.solapamiento)
    except ValueError as exc:
        parser.error(str(exc))
    if not parts:
        parser.error("El texto debe contener al menos una unidad visual.")

    if args.ver in ("tokens", "todo"):
        print("UNIDADES VISUALES: palabras y signos, NO tokens reales de Gemini")
        for index, token in enumerate(visual_tokens(args.texto), 1):
            print(f"{index:2}. {token.group()!r} | caracteres [{token.start()}:{token.end()}]")
        print()

    if args.ver in ("chunks", "todo"):
        print(f"CHUNKS: tamaño {args.tamano}, solapamiento {args.solapamiento} unidades visuales")
        for index, (start, end, text) in enumerate(parts, 1):
            print(f"Chunk {index} | unidades {start + 1}–{end}: {text!r}")
        print()

    if args.ver in ("tokens", "chunks"):
        print("Vista local: no se ha llamado a Vertex AI ni se ha generado JSON de respuesta.")
        return

    session, project, location = connect()
    args.salida.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="ejecucion_", dir=args.salida)).resolve()
    print(f"Se enviarán {len(parts)} peticiones a Vertex AI.")
    print(f"Respuestas JSON: {run_dir}\n")

    for index, (_, _, text) in enumerate(parts, 1):
        response = request_embedding(session, project, location, text)
        response_file = run_dir / f"chunk_{index:03d}.json"
        # Guardamos los bytes completos recibidos, sin sustituir el JSON por el vector.
        response_file.write_bytes(response.content)
        data = response.json()["predictions"][0]["embeddings"]
        values = data["values"]
        stats = data.get("statistics", {})
        print(f"Chunk {index}: {text!r}")
        print(f"Dimensiones: {len(values)} | tokens según Vertex AI: {stats.get('token_count', 'no disponible')}")
        print(f"Truncado: {stats.get('truncated', 'no disponible')}")
        if args.completo:
            print("Vector completo:", json.dumps(values, ensure_ascii=False))
        else:
            print("Primeras 10 dimensiones:", values[:10], "…")
        print(f"JSON original: {response_file}\n")

    print("El vector representa el chunk completo; no es una concatenación de embeddings por token.")


if __name__ == "__main__":
    main()
