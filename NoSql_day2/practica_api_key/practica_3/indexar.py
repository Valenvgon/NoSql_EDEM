"""Genera y guarda un índice local de embeddings de textos e imágenes."""

import argparse
from pathlib import Path

from multimodal import EXTENSIONS, ROOT, conectar, crear_indice, leer_textos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--textos", type=Path, default=ROOT / "datos/textos.json")
    parser.add_argument("--imagenes", type=Path, default=ROOT / "datos/imagenes_ejemplo")
    parser.add_argument("--salida", type=Path, default=ROOT / "resultados")
    args = parser.parse_args()
    try:
        textos = leer_textos(args.textos)
        if not args.imagenes.is_dir():
            raise ValueError(f"La carpeta de imágenes no existe: {args.imagenes}")
        imagenes = sorted(p for p in args.imagenes.iterdir() if p.suffix.lower() in EXTENSIONS)
        if not imagenes:
            raise ValueError("La carpeta no contiene imágenes PNG, JPEG o WebP.")
        print(f"Se realizarán {len(textos) + len(imagenes)} peticiones a Gemini API.")
        output = crear_indice(conectar(), textos, imagenes, args.salida)
        print(f"Siguiente paso: python buscar.py --indice '{output}' --pregunta '¿Dónde hay un gato?'")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"No se pudo completar la indexación: {exc}\n")


if __name__ == "__main__":
    main()
