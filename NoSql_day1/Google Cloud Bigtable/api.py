"""Consulta por sensor y periodo, usando rangos de claves de Bigtable."""
import os
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from google.api_core.exceptions import GoogleAPICallError
from google.cloud import bigtable

load_dotenv(Path(__file__).resolve().parent / ".env")
project = os.getenv("GOOGLE_CLOUD_PROJECT")
if not project:
    raise RuntimeError("Configura GOOGLE_CLOUD_PROJECT en .env")
client = bigtable.Client(project=project)
instance = client.instance(os.getenv("BIGTABLE_INSTANCE_ID", "sensores-lab"))
table_id = os.getenv("BIGTABLE_TABLE_ID", "lecturas")
app = FastAPI(title="Sensores de fábrica — Bigtable", description="Consultas por sensor y tiempo. Los intervalos incluyen el inicio y excluyen el fin.")


class Sensor(str, Enum):
    sensor_1 = "sensor-1"
    sensor_2 = "sensor-2"
    sensor_3 = "sensor-3"


class Perfil(str, Enum):
    primary = "primary"
    replica = "replica"


def utc_key_time(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


@app.get("/lecturas", summary="Consultar lecturas por sensor y rango de tiempo")
def lecturas(
    sensores: Annotated[list[Sensor] | None, Query(description="Selecciona uno o varios; sin selección se consultan los tres.")] = None,
    inicio: Annotated[datetime | None, Query(description="Fecha ISO 8601 con zona horaria. Por defecto: hace una hora.")] = None,
    fin: Annotated[datetime | None, Query(description="Fecha ISO 8601 con zona horaria, exclusiva. Por defecto: ahora.")] = None,
    limite: Annotated[int, Query(ge=1, le=500, description="Máximo total, empezando por las lecturas más antiguas.")] = 100,
    perfil: Perfil = Perfil.primary,
):
    fin = fin or datetime.now(timezone.utc)
    inicio = inicio or fin - timedelta(hours=1)
    if inicio.utcoffset() is None or fin.utcoffset() is None:
        raise HTTPException(422, "Las fechas deben incluir zona horaria, por ejemplo Z o +01:00")
    if inicio >= fin:
        raise HTTPException(422, "inicio debe ser anterior a fin")
    selected = list(dict.fromkeys(sensores or list(Sensor)))
    table = instance.table(table_id, app_profile_id=perfil.value)
    readings = []
    try:
        for sensor in selected:
            start = f"{sensor.value}#{utc_key_time(inicio)}#".encode()
            end = f"{sensor.value}#{utc_key_time(fin)}#".encode()
            for row in table.read_rows(start_key=start, end_key=end, limit=limite):
                cells = row.cells.get("datos", {})
                data = {name.decode(): versions[0].value.decode() for name, versions in cells.items()}
                for name in ("temperatura_c", "humedad_pct", "vibracion_mm_s"):
                    if name in data:
                        data[name] = float(data[name])
                readings.append({"row_key": row.row_key.decode(), **data})
    except GoogleAPICallError as exc:
        raise HTTPException(503, f"Error al consultar Bigtable con el perfil {perfil.value}: {exc.message}") from exc
    readings.sort(key=lambda item: (item["timestamp"], item["row_key"]))
    readings = readings[:limite]
    return {"sensores": [sensor.value for sensor in selected], "inicio_inclusivo": utc_key_time(inicio), "fin_exclusivo": utc_key_time(fin), "perfil": perfil.value, "total": len(readings), "lecturas": readings}
