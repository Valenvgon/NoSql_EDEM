"""Convierte documentos de ejemplo o PDFs en chunks JSONL para BigQuery."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fragmentar(texto: str, tamano: int, solapamiento: int) -> list[str]:
    """Agrupa palabras conservando la puntuación y el texto entre ellas."""
    if tamano < 1 or not 0 <= solapamiento < tamano:
        raise ValueError("El tamaño debe ser positivo y 0 <= solapamiento < tamaño.")
    palabras = list(re.finditer(r"\S+", texto))
    resultado = []
    for inicio in range(0, len(palabras), tamano - solapamiento):
        fin = min(inicio + tamano, len(palabras))
        resultado.append(texto[palabras[inicio].start():palabras[fin - 1].end()])
        if fin == len(palabras):
            break
    return resultado


def paginas_archivo(ruta: Path) -> list[tuple[int | None, str]]:
    """Devuelve páginas numeradas para PDF y una página sin número para TXT."""
    if ruta.suffix.lower() == ".txt":
        return [(None, ruta.read_text(encoding="utf-8"))]
    if ruta.suffix.lower() != ".pdf":
        raise ValueError(f"Formato no soportado: {ruta.name}")
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(str(ruta))
        if reader.is_encrypted:
            raise ValueError(f"El PDF {ruta.name} está cifrado; usa una copia accesible.")
        paginas = []
        for numero, pagina in enumerate(reader.pages, 1):
            texto = pagina.extract_text() or ""
            if not texto.strip():
                print(f"Aviso: {ruta.name}, página {numero}, sin texto extraíble; se omite.", file=sys.stderr)
            paginas.append((numero, texto))
        return paginas
    except PdfReadError as exc:
        raise ValueError(f"No se puede leer el PDF {ruta.name}: {exc}") from exc


def preparar(rutas: list[Path], tamano: int, solapamiento: int) -> list[dict]:
    if tamano < 1 or not 0 <= solapamiento < tamano:
        raise ValueError("El tamaño debe ser positivo y 0 <= solapamiento < tamaño.")
    registros = []
    for ruta in rutas:
        # La identidad incluye nombre y contenido: cambiar el archivo crea otra versión.
        contenido = ruta.read_bytes()
        documento_id = hashlib.sha256(ruta.name.encode("utf-8") + b"\0" + contenido).hexdigest()
        por_documento = 0
        for numero, texto in paginas_archivo(ruta):
            for posicion, fragmento in enumerate(fragmentar(texto, tamano, solapamiento), 1):
                identidad = json.dumps([documento_id, numero, posicion, fragmento], ensure_ascii=False)
                registros.append({
                    "chunk_id": hashlib.sha256(identidad.encode("utf-8")).hexdigest(),
                    "documento_id": documento_id,
                    "documento": ruta.name,
                    "pagina": numero,
                    "posicion": posicion,
                    "texto": fragmento,
                })
                por_documento += 1
        print(f"{ruta.name}: {por_documento} chunks")
        if por_documento == 0:
            print(f"Aviso: {ruta.name} no contiene texto extraíble.", file=sys.stderr)
    # Un mismo archivo indicado dos veces no genera duplicados en la carga.
    return list({registro["chunk_id"]: registro for registro in registros}.values())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    fuente = parser.add_mutually_exclusive_group(required=True)
    fuente.add_argument("--ejemplos", action="store_true", help="Prepara los cuatro textos ficticios incluidos")
    fuente.add_argument("--pdf", type=Path, action="append", help="PDF con texto seleccionable; se puede repetir")
    parser.add_argument("--tamano", type=int, default=100, help="Palabras aproximadas por chunk (por defecto 100)")
    parser.add_argument("--solapamiento", type=int, default=20, help="Palabras repetidas (por defecto 20)")
    parser.add_argument("--salida", type=Path, help="Ruta JSONL nueva; nunca se sobrescribe")
    args = parser.parse_args()
    rutas = sorted((ROOT / "datos" / "ejemplos").glob("*.txt")) if args.ejemplos else args.pdf
    try:
        registros = preparar(rutas, args.tamano, args.solapamiento)
    except (OSError, ValueError, ImportError) as exc:
        parser.exit(1, f"No se pudieron preparar los documentos: {exc}\n")
    if not registros:
        parser.exit(1, "No se obtuvo texto. Comprueba los archivos; los PDF escaneados necesitan OCR.\n")

    if args.salida:
        salida = args.salida
        salida.parent.mkdir(parents=True, exist_ok=True)
    else:
        base = ROOT / "resultados"
        base.mkdir(exist_ok=True)
        salida = Path(tempfile.mkdtemp(prefix="preparacion_", dir=base)) / "chunks.jsonl"
    try:
        with salida.open("x", encoding="utf-8") as archivo:
            for registro in registros:
                archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
    except OSError as exc:
        parser.exit(1, f"No se pudo crear {salida}; no se sobrescriben archivos: {exc}\n")
    print(f"Total: {len(registros)} chunks. Archivo JSONL: {salida.resolve()}")
    print("Siguiente paso: python scripts/cargar_chunks.py --archivo 'RUTA_DEL_JSONL'")


if __name__ == "__main__":
    main()
