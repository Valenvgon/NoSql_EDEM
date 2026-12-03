# Firestore: auditoría de IA y marketplace

Este directorio contiene dos prácticas independientes de **Cloud Firestore en modo Native**:

| Práctica | Base de datos | Qué se aprende |
| --- | --- | --- |
| `01_rag_audit` | `rag-lab` | Registrar usuarios, conversaciones, mensajes y consumo de un asistente. |
| `02_marketplace` | `marketplace-lab` | Crear un catálogo, comprar con una transacción y seguir un pedido. |

Las dos bases se crean en el mismo proyecto de Google Cloud, pero tienen datos e infraestructura Terraform separados. El código está pensado para clase: no tiene autenticación real. No expongas las APIs a Internet ni uses datos personales reales.

## Preparación común

Necesitas un proyecto de Google Cloud de prácticas con facturación activa, Google Cloud CLI (`gcloud`), Terraform 1.5 o superior y Python 3.10 o superior. Tu cuenta debe poder habilitar la API de Firestore, crear bases e índices, y leer y escribir documentos.

Desde `NoSql_day1/Google Cloud Firestore`, ejecuta una sola vez:

```bash
gcloud auth application-default login
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edita `.env` y escribe el ID real del proyecto:

```dotenv
GOOGLE_CLOUD_PROJECT=ID_DE_TU_PROYECTO

# Solo si vas a probar una respuesta real de OpenAI en la práctica 1.
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
```

Los scripts eligen explícitamente sus bases (`rag-lab` y `marketplace-lab`), por lo que la línea `FIRESTORE_DATABASE` que aparece en `.env.example` no se utiliza en el código actual. Puedes dejarla o eliminarla.

Las credenciales de los programas son las de `gcloud auth application-default login`; no necesitas descargar una clave JSON. Mantén activo el entorno virtual en cada terminal con:

```bash
source .venv/bin/activate
```

> **Coste y limpieza:** Firestore y, opcionalmente, OpenAI pueden generar costes. Crea los recursos en un proyecto de prácticas y ejecuta `terraform destroy` al terminar cada práctica.

## Qué hace Terraform

Cada práctica tiene su propio directorio `infra/`, su propio estado local y su propio archivo `terraform.tfvars`. No mezcles los comandos de una con la otra.

| Archivo | Función |
| --- | --- |
| `infra/providers.tf` | Indica la versión de Terraform y del proveedor de Google; configura el proyecto. |
| `infra/variables.tf` | Declara `project_id` y la ubicación de la base. |
| `infra/main.tf` | Habilita la API de Firestore, define los índices de la práctica y llama al módulo. |
| `infra/modules/Firestore/main.tf` | Crea una base de datos Firestore Native. |
| `infra/modules/Firestore/indexes.tf` | Crea los índices compuestos que necesitan las consultas. |
| `infra/terraform.tfvars` | Archivo local que indica tu proyecto y ubicación. Hay que crearlo desde el ejemplo. |

La ubicación se fija al crear cada base. En los ejemplos se usa `europe-west1`; no la cambies después de haber creado la base. Los índices pueden tardar unos minutos en estar listos. Si una consulta indica que falta un índice, espera a que termine de crearse y revisa el estado en la consola de Firestore.

---

## Práctica 1: auditoría de un asistente

### 1. Crear la infraestructura

Desde la raíz `Google Cloud Firestore`, crea tu configuración local y sustituye `ID_DE_TU_PROYECTO` por el ID real:

```bash
cp 01_rag_audit/infra/terraform.tfvars.example 01_rag_audit/infra/terraform.tfvars
```

El resultado debe ser así:

```hcl
# 01_rag_audit/infra/terraform.tfvars
project_id = "ID_DE_TU_PROYECTO"
location   = "europe-west1"
```

Ahora crea la base e índice:

```bash
terraform -chdir=01_rag_audit/infra init
terraform -chdir=01_rag_audit/infra plan
terraform -chdir=01_rag_audit/infra apply
terraform -chdir=01_rag_audit/infra output
```

Terraform crea la base `rag-lab` y el índice que permite buscar las conversaciones de un usuario ordenadas por su última actividad.

### 2. Qué guarda cada script

| Archivo | Qué hace |
| --- | --- |
| `01_rag_audit/chat.py` | Simula un login por email, recibe una pregunta, genera una respuesta y guarda usuario, conversación, dos mensajes y contadores diarios de uso. |
| `01_rag_audit/queries.py` | Muestra las últimas conversaciones de un email, sus mensajes y el consumo diario. |

Al ejecutar `chat.py`, Firestore crea o actualiza:

```text
users/{hash-del-email}
conversations/{id}/messages/{id}
usage_daily/{fecha_modelo}
```

El identificador de usuario es un hash del email normalizado. El email también se guarda en el documento para facilitar la práctica.

### 3. Prueba con el modo simulado (sin OpenAI)

Este es el camino recomendado para empezar: no realiza ninguna llamada externa a OpenAI.

```bash
python 01_rag_audit/chat.py \
  --name 'Ana Pérez' \
  --email ana@example.com \
  --question '¿Cuántos días de vacaciones tengo?'
```

La salida incluye `conversation_id`. Cópialo para añadir un segundo mensaje a la misma conversación:

```bash
python 01_rag_audit/chat.py \
  --name 'Ana Pérez' \
  --email ana@example.com \
  --question '¿Dónde consulto la política completa?' \
  --conversation 'PEGA_AQUI_EL_CONVERSATION_ID'
```

Consulta lo almacenado:

```bash
python 01_rag_audit/queries.py --email ana@example.com
```

El modo `mock` devuelve una respuesta aleatoria, registra el modelo como `mock` y suma cero tokens. Es una demostración de auditoría: no recupera documentos ni crea embeddings, así que no es un RAG completo.

### 4. Prueba opcional con OpenAI

Solo si has configurado `OPENAI_API_KEY` en `.env`, ejecuta:

```bash
python 01_rag_audit/chat.py \
  --name 'Ana Pérez' \
  --email ana@example.com \
  --question 'Resume la política de vacaciones.' \
  --mode openai
```

El script guarda la respuesta, modelo, ID de respuesta y uso de tokens cuando están disponibles. La pregunta se envía a OpenAI, por lo que utiliza únicamente contenido ficticio o autorizado. El historial de la conversación no se envía como contexto al modelo.

### 5. Eliminar la práctica 1

```bash
terraform -chdir=01_rag_audit/infra plan -destroy
terraform -chdir=01_rag_audit/infra destroy
```

Esto elimina permanentemente `rag-lab`, sus índices y todos sus documentos.

---

## Práctica 2: marketplace y reparto

### 1. Crear la infraestructura

Desde la raíz `Google Cloud Firestore`, crea y edita el archivo de variables:

```bash
cp 02_marketplace/infra/terraform.tfvars.example 02_marketplace/infra/terraform.tfvars
```

```hcl
# 02_marketplace/infra/terraform.tfvars
project_id = "ID_DE_TU_PROYECTO"
location   = "europe-west1"
```

Aplica Terraform:

```bash
terraform -chdir=02_marketplace/infra init
terraform -chdir=02_marketplace/infra plan
terraform -chdir=02_marketplace/infra apply
terraform -chdir=02_marketplace/infra output
```

Terraform crea `marketplace-lab` y estos índices compuestos:

| Consulta | Campos del índice |
| --- | --- |
| Productos activos de una categoría por precio | `active`, `category`, `price_cents` |
| Pedidos de un comprador, recientes primero | `buyer_email`, `created_at` descendente |
| Repartos en curso | `status`, `updated_at` |

### 2. Qué hace cada archivo

| Archivo | Qué hace |
| --- | --- |
| `02_marketplace/catalog_api.py` | Crea y consulta productos; también modifica el stock o si el producto está activo. |
| `02_marketplace/orders_api.py` | Crea pedidos con una transacción, descuenta o repone stock y registra los cambios de estado. |
| `02_marketplace/queries.py` | Muestra productos activos por categoría, pedidos de un comprador y repartos en curso. |

Los documentos se organizan así:

```text
products/{product_id}
orders/{order_id}
orders/{order_id}/events/{event_id}
```

Un pedido guarda una copia del nombre y precio del producto en el momento de comprarlo. Así se puede ver el precio histórico aunque el catálogo cambie después.

### 3. Iniciar las dos APIs

Abre dos terminales, ambas en `Google Cloud Firestore` y con `.venv` activo.

Terminal 1, catálogo:

```bash
uvicorn catalog_api:app --app-dir 02_marketplace --port 8001 --reload
```

Terminal 2, pedidos:

```bash
uvicorn orders_api:app --app-dir 02_marketplace --port 8002 --reload
```

Abre las interfaces interactivas:

- Catálogo: [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs)
- Pedidos: [http://127.0.0.1:8002/docs](http://127.0.0.1:8002/docs)

Puedes ejecutar todas las pruebas desde Swagger o con los comandos que siguen.

### 4. Flujo mínimo de prueba

Primero crea un producto. La respuesta devuelve su `id`; cópialo y asígnalo a `PRODUCT_ID` en los siguientes comandos.

```bash
curl -X POST 'http://127.0.0.1:8001/products' \
  -H 'Content-Type: application/json' \
  -d '{"name":"Teclado","seller":"Tienda EDEM","category":"tecnologia","price_cents":2500,"stock":5}'
```

```bash
PRODUCT_ID='PEGA_AQUI_EL_ID_DEL_PRODUCTO'

curl "http://127.0.0.1:8001/products/$PRODUCT_ID"
```

Ahora realiza una compra. Copia el `id` que devuelve y guárdalo como `ORDER_ID`:

```bash
curl -X POST 'http://127.0.0.1:8002/orders' \
  -H 'Content-Type: application/json' \
  -d "{\"product_id\":\"$PRODUCT_ID\",\"buyer_email\":\"ana@example.com\",\"quantity\":2}"
```

```bash
ORDER_ID='PEGA_AQUI_EL_ID_DEL_PEDIDO'

# El stock debe haber bajado de 5 a 3.
curl "http://127.0.0.1:8001/products/$PRODUCT_ID"

# El pedido empieza en CREATED y ya tiene un evento.
curl "http://127.0.0.1:8002/orders/$ORDER_ID"
```

Prueba el recorrido de reparto y devolución:

```bash
curl -X POST "http://127.0.0.1:8002/orders/$ORDER_ID/dispatch"
curl -X POST "http://127.0.0.1:8002/orders/$ORDER_ID/deliver"
curl -X POST "http://127.0.0.1:8002/orders/$ORDER_ID/return-request"
curl -X POST "http://127.0.0.1:8002/orders/$ORDER_ID/return-complete"

# Al completar la devolución, el stock vuelve a aumentar.
curl "http://127.0.0.1:8001/products/$PRODUCT_ID"
```

Para probar una cancelación, crea otro pedido y ejecuta `POST /orders/{order_id}/cancel` antes de entregarlo. Una transición no permitida devuelve HTTP 409, que es el comportamiento esperado.

### 5. Endpoints disponibles

| API | Endpoint | Para qué sirve |
| --- | --- | --- |
| Catálogo | `POST /products` | Crear un producto activo. |
| Catálogo | `GET /products` y `GET /products/{product_id}` | Listar o leer productos. |
| Catálogo | `PATCH /products/{product_id}/stock` | Cambiar el stock absoluto, por ejemplo `{"stock": 10}`. |
| Catálogo | `PATCH /products/{product_id}/status` | Activar o retirar un producto, por ejemplo `{"active": false}`. |
| Pedidos | `POST /orders` | Comprar si hay stock suficiente y el producto está activo. |
| Pedidos | `GET /orders/{order_id}` | Ver el pedido y todos sus eventos. |
| Pedidos | `POST /orders/{order_id}/dispatch` | Cambiar de `CREATED` a `DISPATCHED`. |
| Pedidos | `POST /orders/{order_id}/deliver` | Cambiar de `DISPATCHED` a `DELIVERED`. |
| Pedidos | `POST /orders/{order_id}/cancel` | Cancelar desde `CREATED` o `DISPATCHED` y reponer stock. |
| Pedidos | `POST /orders/{order_id}/return-request` | Solicitar devolución desde `DELIVERED`. |
| Pedidos | `POST /orders/{order_id}/return-complete` | Completar devolución y reponer stock. |

Estas pruebas cubren los endpoints restantes del catálogo. Se ejecutan con el mismo `PRODUCT_ID` del flujo anterior:

```bash
# Listar todos los productos y fijar el stock absoluto en 10.
curl 'http://127.0.0.1:8001/products'
curl -X PATCH "http://127.0.0.1:8001/products/$PRODUCT_ID/stock" \
  -H 'Content-Type: application/json' \
  -d '{"stock":10}'

# Retirar el producto del catálogo y volver a activarlo.
curl -X PATCH "http://127.0.0.1:8001/products/$PRODUCT_ID/status" \
  -H 'Content-Type: application/json' \
  -d '{"active":false}'
curl -X PATCH "http://127.0.0.1:8001/products/$PRODUCT_ID/status" \
  -H 'Content-Type: application/json' \
  -d '{"active":true}'
```

El descuento y la reposición se realizan dentro de transacciones de Firestore para que dos compras simultáneas no vendan más stock del disponible.

### 6. Ejecutar las queries de Firestore

Con las APIs aún en marcha o después de detenerlas, ejecuta:

```bash
python 02_marketplace/queries.py --category tecnologia --email ana@example.com
```

Verás tres bloques: productos activos de la categoría ordenados por precio, pedidos de ese email y pedidos con estado `DISPATCHED`. Compara el resultado con las colecciones `products`, `orders` y `events` en la consola de Firestore.

### 7. Eliminar la práctica 2

Detén los dos servidores con `Ctrl+C` y ejecuta:

```bash
terraform -chdir=02_marketplace/infra plan -destroy
terraform -chdir=02_marketplace/infra destroy
```

Esto elimina permanentemente `marketplace-lab`, sus índices y sus documentos. No elimina el proyecto de Google Cloud ni deshabilita la API de Firestore. Conserva los ficheros de estado de Terraform mientras haya recursos creados, porque son necesarios para destruirlos correctamente.
