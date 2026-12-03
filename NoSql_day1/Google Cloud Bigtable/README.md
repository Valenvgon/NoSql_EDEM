# Bigtable: lecturas de sensores

En esta práctica tres sensores simulados escriben lecturas de una máquina en **Cloud Bigtable**. Después se consultan desde una API local de FastAPI y su página Swagger.

```text
sensor_1 (temperatura, humedad) ─┐
sensor_2 (temperatura) ──────────┼──> Bigtable: lecturas ──> API /docs
sensor_3 (temperatura, vibración)┘
```

## Antes de empezar

Necesitas un proyecto de Google Cloud de prácticas con facturación activa, Google Cloud CLI (`gcloud`), Terraform 1.5 o superior y Python 3.10 o superior. La cuenta debe poder habilitar servicios y administrar Bigtable; las credenciales que usan los scripts necesitan acceso de lectura y escritura a Bigtable (por ejemplo, `roles/bigtable.user`).

> **Coste:** al aplicar Terraform se crea un clúster SSD de Bigtable de un nodo. Genera coste mientras exista, aunque los sensores estén detenidos. Usa un proyecto de prácticas y ejecuta la limpieza al terminar.

Abre una terminal en esta carpeta (`NoSql_day1/Google Cloud Bigtable`) y ejecuta una sola vez:

```bash
gcloud auth application-default login
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
cp infra/terraform.tfvars.examples infra/terraform.tfvars
```

Edita los dos archivos recién creados:

```dotenv
# .env
GOOGLE_CLOUD_PROJECT=ID_DE_TU_PROYECTO
BIGTABLE_INSTANCE_ID=sensores-lab
BIGTABLE_TABLE_ID=lecturas
```

```hcl
# infra/terraform.tfvars
project_id = "ID_DE_TU_PROYECTO"
enable_replica = false
```

El ID del proyecto debe ser el mismo en ambos archivos. Si cambias `instance_id` en Terraform, cambia también `BIGTABLE_INSTANCE_ID` en `.env`. No hacen falta claves JSON: los programas usan las credenciales de aplicación de Google (`gcloud auth application-default login`).

## Ruta rápida

Cuando hayas configurado los archivos anteriores, estos son los pasos de la práctica:

```bash
# 1. Crear Bigtable
terraform -chdir=infra init
terraform -chdir=infra plan
terraform -chdir=infra apply

# 2. En tres terminales distintas, con .venv activado
python sensor_1.py
python sensor_2.py
python sensor_3.py

# 3. En una cuarta terminal, con .venv activado
uvicorn api:app --port 8003 --reload
```

Abre [http://127.0.0.1:8003/docs](http://127.0.0.1:8003/docs), ejecuta `GET /lecturas` y comprueba que llegan lecturas.

## Qué crea Terraform

Los archivos de `infra/` no contienen datos de sensores: crean la infraestructura que los recibe.

| Archivo | Qué hace |
| --- | --- |
| `infra/main.tf` | Habilita las APIs de Bigtable y llama al módulo. También muestra como salida la instancia, la tabla y los perfiles. |
| `infra/variables.tf` | Define proyecto, ID de instancia, zona principal y opción de réplica. |
| `infra/modules/Bigtable/main.tf` | Crea la instancia, el clúster principal SSD, la tabla `lecturas`, la familia de columnas `datos` y el perfil `primary`. |
| `infra/modules/Bigtable/*.tf` | Declara las variables y salidas internas del módulo. |
| `infra/terraform.tfvars` | Es tu configuración local: proyecto y si quieres réplica. No se sube a Git. |

La configuración inicial crea:

- Una instancia llamada `sensores-lab` en `europe-west1-b`.
- Una tabla llamada `lecturas` con una familia de columnas llamada `datos`.
- Un perfil de aplicación `primary`, que usan los sensores y la API por defecto.

Tras el `apply`, puedes comprobar los valores creados con:

```bash
terraform -chdir=infra output
```

La creación de Bigtable puede tardar varios minutos. No continúes con los sensores hasta que `terraform apply` haya terminado correctamente.

## Scripts de la práctica

| Archivo | Qué prueba | Frecuencia |
| --- | --- | --- |
| `sensor_1.py` | Escribe temperatura y humedad ambiente. | Cada 3 segundos |
| `sensor_2.py` | Escribe temperatura del motor. | Cada 4 segundos |
| `sensor_3.py` | Escribe temperatura y vibración del rodamiento. | Cada 5 segundos |
| `api.py` | Expone las lecturas por sensor y periodo mediante FastAPI. | Se inicia con Uvicorn |

Cada sensor imprime en pantalla la fila que acaba de guardar. Para detener cualquiera de ellos, pulsa `Ctrl+C` en su terminal.

## Ejecutar y probar los sensores

Abre tres terminales. En cada una entra en esta carpeta y activa el entorno virtual:

```bash
source .venv/bin/activate
```

Ejecuta un sensor en cada terminal:

```bash
python sensor_1.py
```

```bash
python sensor_2.py
```

```bash
python sensor_3.py
```

Espera unos segundos: verás JSON con una `row_key` y los valores generados. Los valores son aleatorios y solo sirven para la práctica.

## Modelo de datos y consulta

Cada lectura ocupa una fila. Su clave tiene este formato:

```text
sensor-1#2026-01-10T10:15:30.123456Z#f35ef76a82f044b38e76a50569dce4a7
```

- El primer fragmento identifica el sensor.
- La fecha UTC permite ordenar las lecturas de ese sensor por tiempo.
- El UUID evita que dos lecturas con la misma fecha sobrescriban la misma fila.

Dentro de la familia `datos` se guardan `sensor_id`, `timestamp`, `maquina`, `temperatura_c` y, según el sensor, `humedad_pct` o `vibracion_mm_s`.

Bigtable ordena las claves. Por eso la API construye un rango de claves para cada sensor y periodo: no necesita leer la tabla completa para responder a esta consulta. El UUID evita colisiones, pero no distribuye las escrituras de un mismo sensor; eso sería relevante al diseñar una solución a gran escala.

## API y queries

En una cuarta terminal, desde esta carpeta y con el entorno virtual activo, inicia la API:

```bash
uvicorn api:app --port 8003 --reload
```

La API ofrece una única consulta: `GET /lecturas`.

| Parámetro | Uso |
| --- | --- |
| `sensores` | Se puede repetir para elegir `sensor-1`, `sensor-2` o `sensor-3`. Si no se envía, consulta los tres. |
| `inicio` | Fecha ISO 8601 con zona horaria. Incluida en el resultado. |
| `fin` | Fecha ISO 8601 con zona horaria. No incluida en el resultado. |
| `limite` | Número total máximo de resultados, entre 1 y 500. Por defecto, 100. |
| `perfil` | `primary` por defecto; `replica` solo existe si activaste la réplica. |

Si no indicas fechas, se consulta la última hora. Prueba estas consultas mientras los sensores están funcionando:

```bash
# Los tres sensores durante la última hora
curl 'http://127.0.0.1:8003/lecturas'

# Dos sensores, máximo 20 lecturas entre ambos
curl 'http://127.0.0.1:8003/lecturas?sensores=sensor-1&sensores=sensor-2&limite=20'

# Un intervalo concreto: las fechas llevan siempre zona horaria (Z = UTC)
curl 'http://127.0.0.1:8003/lecturas?sensores=sensor-1&inicio=2026-01-10T10:00:00Z&fin=2026-01-10T11:00:00Z'
```

También puedes abrir Swagger en [http://127.0.0.1:8003/docs](http://127.0.0.1:8003/docs), pulsar **Try it out**, rellenar los parámetros y pulsar **Execute**. La API no tiene autenticación: úsala únicamente en local.

## Réplica opcional

La réplica sirve para observar que dos clústeres acceden a la misma tabla. Añade coste porque crea un segundo clúster SSD de un nodo.

1. En `infra/terraform.tfvars`, cambia a `enable_replica = true`.
2. Ejecuta:

   ```bash
   terraform -chdir=infra plan
   terraform -chdir=infra apply
   ```

3. Cuando termine, consulta las mismas lecturas usando `perfil=primary` y `perfil=replica`:

   ```bash
   curl 'http://127.0.0.1:8003/lecturas?sensores=sensor-1&limite=10&perfil=primary'
   curl 'http://127.0.0.1:8003/lecturas?sensores=sensor-1&limite=10&perfil=replica'
   ```

Los sensores siempre escriben con `primary`. La réplica recibe cambios de forma asíncrona, por lo que una lectura reciente puede tardar en verse. Los perfiles de este laboratorio envían cada petición a un único clúster; no implementan conmutación automática.

## Finalizar y limpiar

Detén la API y los tres sensores con `Ctrl+C`. Después, desde esta carpeta:

```bash
terraform -chdir=infra plan -destroy
terraform -chdir=infra destroy
```

La destrucción borra de forma permanente la instancia, sus clústeres, la tabla y todas las lecturas. No borra el proyecto de Google Cloud ni deshabilita las APIs. Conserva `infra/terraform.tfstate` mientras tengas recursos creados: Terraform lo necesita para poder eliminarlos.
