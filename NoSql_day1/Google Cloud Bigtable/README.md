# Bigtable: sensores de una máquina

Una máquina tiene tres sensores simulados que escriben continuamente en una tabla de Bigtable. Una API FastAPI consulta las lecturas desde Swagger (`/docs`) por sensor y periodo. Terraform crea la instancia, la tabla, la familia de columnas y los perfiles de aplicación; opcionalmente crea una réplica en otra zona.

```text
sensor 1: temperatura + humedad ─┐
sensor 2: temperatura ────────────┼──> Bigtable: lecturas ──> FastAPI /docs
sensor 3: temperatura + vibración ┘          │
                                      réplica opcional
```

## Antes de empezar

Necesitas un proyecto de Google Cloud con facturación activa, permisos para habilitar APIs y crear Bigtable, Terraform >= 1.5, Python >= 3.10 y Google Cloud CLI. Para ejecutar los scripts, el usuario de Application Default Credentials necesita permisos de lectura y escritura de datos de Bigtable, por ejemplo `roles/bigtable.user`; para Terraform hacen falta también permisos de administración de Bigtable y de servicios del proyecto. Usa un proyecto de prácticas.

**Bigtable genera costes mientras existan los clústeres, incluso sin ejecutar sensores.** La configuración inicial crea un clúster SSD de un nodo; activar la réplica añade otro clúster facturable. Consulta [precios de Bigtable](https://cloud.google.com/bigtable/pricing) y cuotas de tu proyecto antes de aplicar. No se crea ni se modifica ningún recurso hasta ejecutar `terraform apply`.

Abre una terminal en esta carpeta, `Google Cloud Bigtable`:

```bash
gcloud auth application-default login
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
cp infra/terraform.tfvars.example infra/terraform.tfvars
```

Edita `.env` y `infra/terraform.tfvars`: pon **el mismo ID real del proyecto** en `GOOGLE_CLOUD_PROJECT` y `project_id`. Si cambias `instance_id` en Terraform, pon el mismo valor en `BIGTABLE_INSTANCE_ID`. La tabla se llama `lecturas`. No hace falta guardar claves JSON: los scripts usan Application Default Credentials.

## 1. Crear infraestructura

Desde esta misma carpeta:

```bash
terraform -chdir=infra init
terraform -chdir=infra plan
terraform -chdir=infra apply
```

Revisa el plan y espera a que termine: la instancia puede tardar varios minutos. El módulo `infra/modules/Bigtable` crea la instancia, la tabla `lecturas`, la familia `datos` y el perfil `primary`. Terraform habilita las APIs necesarias y las deja habilitadas al destruir. Conserva `infra/terraform.tfstate` y `infra/.terraform.lock.hcl`; el estado local permite gestionar y destruir los recursos de esta práctica.

## 2. Iniciar los sensores

Abre **tres terminales**, cada una situada en `Google Cloud Bigtable` y con el entorno virtual activado (`source .venv/bin/activate`). Ejecuta uno por terminal:

```bash
python sensor_1.py
```

```bash
python sensor_2.py
```

```bash
python sensor_3.py
```

Los sensores escriben cada 3, 4 y 5 segundos respectivamente e imprimen la lectura y su clave tras confirmar la escritura. `Ctrl+C` detiene cada proceso. Son valores aleatorios para la clase, no modelos físicos ni una solución IoT de producción. Si falla una escritura el proceso termina y muestra el error; no hay cola persistente, reintentos de aplicación ni recuperación de mensajes pendientes.

## 3. Consultar desde Swagger

En una **cuarta terminal**, también en `Google Cloud Bigtable` y con el entorno activado:

```bash
uvicorn api:app --port 8003 --reload
```

Abre [http://127.0.0.1:8003/docs](http://127.0.0.1:8003/docs), despliega `GET /lecturas`, pulsa **Try it out** y selecciona uno, dos o tres valores en `sensores`; si no seleccionas ninguno se consultan los tres. Deja `inicio` y `fin` vacíos para ver la última hora, o introduce fechas ISO 8601 con zona horaria, por ejemplo `2026-01-10T10:00:00Z` y `2026-01-10T11:00:00Z`. El inicio es inclusivo y el fin exclusivo. Pulsa **Execute** para ver el JSON con los valores y la clave de cada fila.

Por ejemplo, esta consulta pide dos sensores en la última hora:

```bash
curl 'http://127.0.0.1:8003/lecturas?sensores=sensor-1&sensores=sensor-2&limite=20'
```

El límite, entre 1 y 500, es **total** y devuelve las lecturas más antiguas del intervalo. El servidor solicita hasta ese límite por sensor, combina y ordena los resultados cronológicamente. Si quieres lecturas recientes, reduce el intervalo; no hay paginación en esta práctica. Las mediciones adicionales aparecen cuando existen. Consulta también la tabla `lecturas` en la consola de Bigtable para relacionar las filas con la respuesta de la API. La API es didáctica, no incluye autenticación: úsala solo en local.

## 4. Explicar el modelo de datos

Cada mensaje es una fila, con una clave como:

```text
sensor-1#2026-01-10T10:15:30.123456Z#f35ef76a82f044b38e76a50569dce4a7
```

El prefijo identifica el sensor, la fecha UTC con precisión fija ordena sus lecturas cronológicamente, y el UUID evita colisiones si llegan mensajes con la misma fecha. Las columnas de la familia `datos` almacenan `sensor_id`, `timestamp`, `maquina`, `temperatura_c` y, según el sensor, `humedad_pct` o `vibracion_mm_s`. El timestamp en la clave representa la hora del sensor; la versión temporal de cada celda la asigna Bigtable al recibir la escritura y es un concepto distinto.

Bigtable ordena las claves por bytes. La API construye un rango de claves por cada sensor y periodo; no necesita recorrer la tabla completa ni aplicar un filtro de tiempo a todas las filas. Esta estructura es apropiada para las consultas de la práctica. A gran escala, un dispositivo muy activo puede concentrar escrituras consecutivas: se deberían estudiar distribución de claves, volumen, patrón de lectura y un posible particionado; el UUID al final evita colisiones, pero **no** dispersa las escrituras de ese sensor.

## 5. Réplica opcional

Para mostrar replicación real de Bigtable, cambia `enable_replica = true` en `infra/terraform.tfvars`, revisa `terraform -chdir=infra plan` y aplica con `terraform -chdir=infra apply`. Se crea un segundo clúster de un nodo en otra zona y el perfil `replica`. Comprueba en la consola que la tabla está preparada en ambos clústeres antes de leer. Ambos clústeres tienen coste, aunque los sensores estén detenidos.

Los sensores escriben mediante `primary`. En Swagger, consulta el mismo rango primero con `perfil=primary` y después con `perfil=replica`. Son dos rutas a la misma tabla, no dos tablas ni sensores duplicados. Bigtable copia los cambios de forma asíncrona: una lectura desde la réplica puede tardar en aparecer; no está garantizado que el retraso sea visible en cada intento. Leer y escribir en el clúster principal permite ver la escritura confirmada. Estos perfiles usan enrutamiento a un único clúster y **no realizan conmutación automática**. Para alta disponibilidad automática habría que diseñar un perfil multiclúster y asumir su consistencia eventual; también hay que situar los clientes de forma apropiada. [Documentación de replicación](https://cloud.google.com/bigtable/docs/replication-overview).

## ¿Y Pub/Sub?

En esta primera práctica los sensores escriben directamente para poder enseñar Bigtable, claves y rangos con pocas piezas. Pub/Sub sería útil para desacoplar productores y consumidores, absorber picos y permitir que varios sistemas procesen los eventos. Requiere gestionar permisos, entrega, reintentos y posibles duplicados, además de costes y más recursos. Una evolución sería `sensores → Pub/Sub → suscripción Bigtable`; la [suscripción Bigtable de Pub/Sub](https://cloud.google.com/pubsub/docs/bigtable-subscriptions) figura como **Preview**, por lo que conviene comprobar disponibilidad y limitaciones antes de usarla. También se puede usar un consumidor o Dataflow si se necesitan transformaciones más complejas. Esta práctica no crea Pub/Sub.

## 6. Finalizar y eliminar recursos

Detén los tres sensores y Uvicorn con `Ctrl+C`. Desde `Google Cloud Bigtable`:

```bash
terraform -chdir=infra plan -destroy
terraform -chdir=infra destroy
```

**La destrucción elimina permanentemente la instancia, todos sus clústeres, tablas y lecturas.** Revisa el proyecto y el plan antes de confirmar. La protección de borrado está desactivada expresamente para este laboratorio; no uses esta configuración para datos que quieras conservar. Las APIs habilitadas permanecen activas. Si borras manualmente recursos fuera de Terraform, revisa el estado y el plan antes de continuar.
