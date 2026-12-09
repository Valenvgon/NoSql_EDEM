"""Configuración compartida de la práctica; no contiene credenciales."""
import os
import re

from dotenv import load_dotenv
from google.cloud import bigquery

load_dotenv()


def config():
    keys = ("GOOGLE_CLOUD_PROJECT", "GOOGLE_CLOUD_LOCATION", "GCS_BUCKET", "BIGQUERY_DATASET", "BIGQUERY_CONNECTION")
    missing = [key for key in keys if not os.getenv(key)]
    if missing:
        raise ValueError(f"Faltan variables en .env: {', '.join(missing)}")
    result = {key: os.environ[key] for key in keys}
    # Los identificadores se interpolan en SQL; los datos se pasan como parámetros.
    for key in ("GOOGLE_CLOUD_PROJECT", "GOOGLE_CLOUD_LOCATION", "GCS_BUCKET", "BIGQUERY_DATASET", "BIGQUERY_CONNECTION"):
        if not re.fullmatch(r"[A-Za-z0-9_-]+", result[key]):
            raise ValueError(f"Identificador no válido: {key}")
    return result


def ids(c):
    dataset = f"{c['GOOGLE_CLOUD_PROJECT']}.{c['BIGQUERY_DATASET']}"
    connection = f"{c['GOOGLE_CLOUD_PROJECT']}.{c['GOOGLE_CLOUD_LOCATION']}.{c['BIGQUERY_CONNECTION']}"
    return dataset, connection


def query(client, sql, params=()):
    job = client.query(sql, job_config=bigquery.QueryJobConfig(query_parameters=list(params)))
    return list(job.result())
