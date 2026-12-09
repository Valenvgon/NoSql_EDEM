"""Busca textos e imágenes con una pregunta y ordena por similitud coseno."""

import argparse
from pathlib import Path

from multimodal import buscar, cargar_indice, conectar, estado_imagen, vector_texto


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--indice", required=True, type=Path, help="Ruta del indice.json creado por indexar.py")
    parser.add_argument("--pregunta", required=True, help="Búsqueda en lenguaje natural")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()
    try:
        indice = cargar_indice(args.indice)
        if not args.pregunta.strip() or args.top_k < 1:
            raise ValueError("La pregunta no puede estar vacía y top-k debe ser positivo.")
        print("Se realizará una petición a Gemini API para vectorizar la pregunta.")
        query = vector_texto(conectar(), args.pregunta, consulta=True)
        results = buscar(indice, query, args.top_k)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"No se pudo buscar: {exc}\n")
    print(f"\nPregunta: {args.pregunta}")
    print(f"Embedding: {len(query)} dimensiones; primeras 10: {query[:10]}")
    for pos, item in enumerate(results, 1):
        contenido = item["contenido"] if item["tipo"] == "texto" else item["ruta"]
        print(f"{pos}. [{item['tipo']}] similitud={item['similitud']:.4f} "
              f"distancia={item['distancia']:.4f} | {contenido}")
        if item["tipo"] == "imagen":
            state = estado_imagen(item)
            if state != "original":
                print(f"   Imagen {state}: el vector pertenece al archivo original; vuelve a indexar si cambió.")


if __name__ == "__main__":
    main()
