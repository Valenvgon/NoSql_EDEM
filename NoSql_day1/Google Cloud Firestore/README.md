# Dos prácticas con Google Cloud Firestore

Dos bases de datos independientes en modo Native y dos casos didácticos: una auditoría de conversaciones con IA y un marketplace con catálogo, compras y reparto. El código es para clase: los usuarios y las APIs no incluyen autenticación ni autorización reales. No expongas las APIs a Internet ni uses datos personales reales.

## Preparación

Necesitas un proyecto de Google Cloud dedicado a la práctica, facturación habilitada, Terraform, Google Cloud CLI y Python 3.10 o superior. El usuario necesita permisos para habilitar la API y crear, consultar y borrar bases e índices de Firestore, además de leer y escribir documentos. Comprueba las cuotas y los costes de Google Cloud y, si se utiliza, de OpenAI.

Desde esta carpeta:

```bash
gcloud auth application-default login
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edita `.env` con el **ID del proyecto**, no su nombre visible. Ambos programas usan Application Default Credentials; no hace falta descargar claves JSON. La clave OpenAI es opcional y debe permanecer en `.env`, nunca en Git. Ejecuta todos los scripts y servidores desde esta carpeta, donde se encuentra `.env`.

Los estados Terraform son locales e independientes. Mantén los ficheros de estado para poder destruir los recursos creados. Cada configuración administra el recurso de habilitación de la API Firestore, pero deja la API habilitada al destruir para no afectar a otros recursos del proyecto. Los índices pueden tardar varios minutos en estar disponibles. La ubicación se establece al crear la base y no puede cambiarse sin recrearla.

Cada práctica tiene `infra/main.tf`, `variables.tf`, `variables.tfvars`, `providers.tf` y un módulo local `infra/modules/Firestore`. El `main.tf` de cada práctica define los índices que necesita y se los pasa al módulo, que crea tanto la base como los índices. El módulo separa sus recursos en `main.tf` e `indexes.tf`, y sus entradas y salidas en `variables.tf` y `outputs.tf`. Antes de ejecutar Terraform, edita el `variables.tfvars` de la práctica y sustituye `TU_PROYECTO` por el ID real. Terraform no carga automáticamente este nombre de archivo, por lo que se indica con `-var-file=variables.tfvars` en cada comando de planificación, aplicación y destrucción. No guardes secretos en ese archivo.

## 1. Auditoría de un asistente

Los scripts de esta práctica se conectan directamente a la base `rag-lab`. Desde esta carpeta:

```bash
terraform -chdir=01_rag_audit/infra init
terraform -chdir=01_rag_audit/infra plan -var-file=variables.tfvars
terraform -chdir=01_rag_audit/infra apply -var-file=variables.tfvars
python 01_rag_audit/chat.py --name 'Ana Pérez' --email ana@example.com --question '¿Cuántos días de vacaciones tengo?'
python 01_rag_audit/queries.py --email ana@example.com
```

El script devuelve el ID de conversación. Para añadir otra interacción, usa `--conversation ID_DEVUELTO`; el email debe ser el mismo. El login es una identificación simulada por email, no verifica la identidad. En Firestore puedes explorar `users`, `conversations`, la subcolección `messages` y `usage_daily`. El identificador de usuario es un hash del email normalizado; el email también se guarda en el documento.

Por defecto responde aleatoriamente (`mock`), con tokens nulos y contadores de tokens a cero. Para llamar a OpenAI, configura `OPENAI_API_KEY` y opcionalmente `OPENAI_MODEL` en `.env`, y añade `--mode openai` al comando. Se guardan respuesta, modelo devuelto, ID de respuesta y uso real de tokens cuando está disponible. Una llamada fallida no se registra; si OpenAI responde pero falla Firestore, puede existir consumo sin registro local. No se conserva el historial como contexto enviado al modelo. La respuesta se solicita con `store=False` y un límite de salida; consulta las condiciones de tratamiento de datos del proveedor antes de utilizar información real.

Este ejemplo almacena la actividad de un asistente, pero no recupera documentos ni crea embeddings: por tanto, es una simulación de la capa de auditoría de un RAG, no un RAG completo. Las preguntas se pueden enviar a OpenAI; usa datos ficticios.

Cuando termine la práctica, revisa la base objetivo y destrúyela:

```bash
terraform -chdir=01_rag_audit/infra plan -destroy -var-file=variables.tfvars
terraform -chdir=01_rag_audit/infra destroy -var-file=variables.tfvars
```

**La destrucción elimina permanentemente la base `rag-lab` y todos sus datos.** Comprueba antes en la consola que el proyecto y la base son los esperados. Si ya existía una base con ese nombre, Terraform no la adopta automáticamente. No importes una base con datos que quieras conservar.

## 2. Marketplace y reparto

Los scripts de esta práctica se conectan directamente a la base `marketplace-lab`. Crea la nueva base y sus índices:

```bash
terraform -chdir=02_marketplace/infra init
terraform -chdir=02_marketplace/infra plan -var-file=variables.tfvars
terraform -chdir=02_marketplace/infra apply -var-file=variables.tfvars
```

En dos terminales, desde esta carpeta y con el entorno virtual activado:

```bash
uvicorn catalog_api:app --app-dir 02_marketplace --port 8001 --reload
```

```bash
uvicorn orders_api:app --app-dir 02_marketplace --port 8002 --reload
```

Abre `http://127.0.0.1:8001/docs` y `http://127.0.0.1:8002/docs`. En la primera API crea un producto con `POST /products`:

```json
{"name":"Teclado", "seller":"Tienda EDEM", "category":"tecnologia", "price_cents":2500, "stock":5}
```

Copia su `id` y, en la segunda API, realiza `POST /orders`:

```json
{"product_id":"ID_DEL_PRODUCTO", "buyer_email":"ana@example.com", "quantity":2}
```

Copia el ID del pedido. Con `GET /orders/{order_id}` puedes consultar sus datos y eventos. Para modificar el estado usa `POST /orders/{order_id}/{action}` y una de estas acciones:

```text
CREATED ──dispatch──> DISPATCHED ──deliver──> DELIVERED
   │                       │                       │
   └────── cancel ─────────┘              return-request
                                                   ↓
                                          RETURN_REQUESTED
                                                   │ return-complete
                                                   ↓
                                               RETURNED
```

`cancel` permite cancelar incluso un reparto en curso y repone el stock. La devolución se solicita y después se completa, reponiendo stock al completarla. Las transiciones inválidas devuelven HTTP 409. El catálogo permite cambiar stock absoluto y activar o retirar productos. Las compras comprueban y descuentan el stock dentro de una transacción, y guardan una copia del nombre y precio del producto en el pedido.

Consulta los datos desde Python y compara los resultados con la consola de Firestore:

```bash
python 02_marketplace/queries.py --category tecnologia --email ana@example.com
```

Las consultas muestran productos activos de una categoría por precio, pedidos del comprador y repartos en curso. Los índices compuestos correspondientes están en Terraform. En la consola explora `products`, `orders` y la subcolección `events` de cada pedido.

Al acabar, detén los servidores con Ctrl+C y destruye la segunda base:

```bash
terraform -chdir=02_marketplace/infra plan -destroy -var-file=variables.tfvars
terraform -chdir=02_marketplace/infra destroy -var-file=variables.tfvars
```

**Esto elimina permanentemente `marketplace-lab` y sus datos.** Terraform no borra el proyecto ni deshabilita Firestore. Google puede tardar unos minutos en permitir reutilizar el mismo ID de base después de borrarla.
