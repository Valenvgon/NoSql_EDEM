"""Sensor 3: temperatura y vibración del rodamiento de la máquina."""
import json
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from google.cloud import bigtable

load_dotenv(Path(__file__).resolve().parent / ".env")
project = os.getenv("GOOGLE_CLOUD_PROJECT")
if not project:
    raise RuntimeError("Configura GOOGLE_CLOUD_PROJECT en .env")
client = bigtable.Client(project=project)
table = client.instance(os.getenv("BIGTABLE_INSTANCE_ID", "sensores-lab")).table(os.getenv("BIGTABLE_TABLE_ID", "lecturas"), app_profile_id="primary")

while True:
    timestamp = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
    key = f"sensor-3#{timestamp}#{uuid4().hex}"
    values = {"sensor_id": "sensor-3", "timestamp": timestamp, "maquina": "maquina-01", "temperatura_c": round(random.uniform(35, 75), 2), "vibracion_mm_s": round(random.uniform(0.1, 8), 2)}
    row = table.direct_row(key.encode())
    for name, value in values.items():
        row.set_cell("datos", name.encode(), str(value).encode())
    row.commit()
    print(json.dumps({"row_key": key, **values}, ensure_ascii=False), flush=True)
    time.sleep(5)
