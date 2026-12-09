"""Carga un JSONL de chunks a BigQuery sin reemplazar los datos existentes."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
from google.cloud import bigquery

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = [
    bigquery.SchemaField("chunk_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("documento_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("documento", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("pagina", "INTEGER", mode="NULLABLE"),
    bigquery.SchemaField("posicion", "INTEGER", mode="REQUIRED"),
    bigquery.SchemaField("texto", "STRING", mode="REQUIRED"),
]


def validar_jsonl(ruta: Path) -> int:
    identificadores = set()
    with ruta.open(encoding="utf-8") as archivo:
        for numero, linea in enumerate(archivo, 1):
            if not linea.strip():
                raise ValueError(f"Línea {numero}: no se permiten líneas vacías.")
            registro = json.loads(linea)
            if not isinstance(registro, dict) or set(registro) != {campo.name for campo in SCHEMA}:
                raise ValueError(f"Línea {numero}: campos inesperados o incompletos.")
            for campo in ("chunk_id", "documento_id", "documento", "texto"):
                if not isinstance(registro[campo], str) or not registro[campo].strip():
                    raise ValueError(f"Línea {numero}: {campo} debe ser un texto no vacío.")
            if type(registro["posicion"]) is not int or registro["posicion"] < 1:
                raise ValueError(f"Línea {numero}: posicion debe ser un entero positivo.")
            if registro["pagina"] is not None and (type(registro["pagina"]) is not int or registro["pagina"] < 1):
                raise ValueError(f"Línea {numero}: pagina debe ser null o un entero positivo.")
            if registro["chunk_id"] in identificadores:
                raise ValueError(f"Línea {numero}: chunk_id duplicado en el archivo.")
            identificadores.add(registro["chunk_id"])
    if not identificadores:
        raise ValueError("El archivo no contiene chunks.")
    return len(identificadores)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archivo", required=True, type=Path, help="JSONL generado por preparar_pdf.py")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    proyecto = os.getenv("GOOGLE_CLOUD_PROJECT", "")
    dataset = os.getenv("BIGQUERY_DATASET", "practica_embeddings")
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "europe-west1")
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,61}[a-z0-9]", proyecto):
        parser.error("Configura un GOOGLE_CLOUD_PROJECT válido en .env o en el entorno.")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,1023}", dataset):
        parser.error("BIGQUERY_DATASET debe contener letras, números y guiones bajos.")
    try:
        cantidad = validar_jsonl(args.archivo)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.exit(1, f"No se pudo validar el JSONL: {exc}\n")

    destino = f"{proyecto}.{dataset}.chunks_originales"
    temporal = f"{proyecto}.{dataset}._carga_{uuid.uuid4().hex}"
    cliente = bigquery.Client(project=proyecto, location=location)
    config = bigquery.LoadJobConfig(
        schema=SCHEMA,
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        write_disposition=bigquery.WriteDisposition.WRITE_EMPTY,
    )
    print(f"Cargando {cantidad} chunks en {destino} mediante {temporal}.")
    try:
        with args.archivo.open("rb") as archivo:
            cliente.load_table_from_file(archivo, temporal, job_config=config, location=location).result()
        # Una tabla de preparación exclusiva evita sobrescribir la tabla del alumno.
        consulta = f"""
        MERGE `{destino}` AS destino
        USING `{temporal}` AS origen
        ON destino.chunk_id = origen.chunk_id
        WHEN NOT MATCHED THEN
          INSERT (chunk_id, documento_id, documento, pagina, posicion, texto)
          VALUES (origen.chunk_id, origen.documento_id, origen.documento,
                  origen.pagina, origen.posicion, origen.texto)
        """
        job = cliente.query(consulta, location=location)
        job.result()
    except Exception as exc:
        print(f"Carga incompleta. Si se creó la tabla temporal, revísala: {temporal}", file=sys.stderr)
        parser.exit(1, f"BigQuery informó del error: {exc}\n")
    try:
        cliente.delete_table(temporal, not_found_ok=True)
    except Exception as exc:
        print(f"La carga terminó, pero no se pudo borrar {temporal}: {exc}", file=sys.stderr)
    print(f"Carga terminada. Filas nuevas: {job.num_dml_affected_rows}; ya existentes: no se modifican.")


if __name__ == "__main__":
    main()
