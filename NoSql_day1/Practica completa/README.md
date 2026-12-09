# EDEM NoSQL Message Board

Laboratorio práctico mínimo para el Máster en Big Data & Cloud de EDEM. Construye un tablón de mensajes donde el navegador sirve archivos estáticos desde Cloud Storage, llama a una API Python en Cloud Run y esta guarda los datos en Cloud Firestore.

El objetivo no es crear una aplicación de producción: es poder explicar y reproducir en clase la separación entre **almacenamiento de objetos estáticos** y una **base de datos documental NoSQL**.

## Objetivos de aprendizaje

- Distinguir Cloud Storage (buckets y objetos) de Firestore (colecciones y documentos).
- Publicar un frontend HTML, CSS y JavaScript sin herramientas de compilación.
- Crear una API REST mínima con FastAPI y desplegarla en Cloud Run.
- Ejecutar operaciones CRUD sobre documentos Firestore desde el backend.
- Comprender el uso de una cuenta de servicio, IAM, CORS, índices y credenciales por defecto de aplicación.
- Ejecutar y limpiar recursos teniendo en cuenta su coste.

## Arquitectura

```mermaid
flowchart TD
    B["Navegador del estudiante"] -->|"Carga HTML/CSS/JS"| S["Cloud Storage\nobjetos estáticos públicos"]
    B -->|"HTTPS REST: fetch()"| R["Cloud Run\nPython + FastAPI"]
    R -->|"Google Cloud SDK\ncuenta de servicio + IAM"| F["Cloud Firestore\ncolección messages"]
```

El navegador **nunca** se conecta a Firestore. Solo Cloud Run usa el SDK de Google Cloud y sus credenciales de aplicación.

El diagrama puede abrirse y editarse directamente en diagrams.net: [architecture.drawio](docs/architecture.drawio).

## Servicios de Google Cloud

| Servicio | Papel en el laboratorio |
| --- | --- |
| Cloud Storage | Guarda y entrega `index.html`, CSS, JavaScript y la configuración pública de la URL de la API. |
| Cloud Run | Ejecuta el contenedor Python bajo demanda, de 0 a 2 instancias. Expone la API REST pública del ejercicio. |
| Cloud Firestore | Base de datos documental Native Mode. La colección `messages` persiste los mensajes creados por la API. |
| IAM | Da a la cuenta de servicio dedicada de Cloud Run el rol `roles/datastore.user`; no se usan claves JSON. |

## Estructura

```text
.
├── frontend/                 # Sitio estático sin build
├── backend/
│   ├── app/                  # FastAPI y acceso explícito a Firestore
│   ├── tests/                # pytest con un Firestore falso en memoria
│   ├── Dockerfile
│   └── requirements.txt
├── docs/                     # Guía didáctica y resolución de problemas
├── infra/                    # Raíz exclusiva de Terraform
│   ├── main.tf               # Mapa y dependencias entre módulos
│   ├── modules/
│   │   ├── project_services/ # APIs que se habilitan en el proyecto
│   │   ├── firestore/        # Base de datos e índice compuesto
│   │   ├── cloud_run_api/    # Código, IAM, Cloud Run y bucket privado
│   │   └── static_website/   # Bucket público y objetos del frontend
│   ├── variables.tf          # Entradas del despliegue
│   ├── outputs.tf            # URL pública del sitio y de la API
│   ├── versions.tf           # Versiones de proveedores Terraform
│   └── terraform.tfvars.example
└── .gitignore
```

La raíz exclusiva de Terraform es `infra/`: entra en ella antes de ejecutar
`init`, `plan`, `apply` o `destroy`. Cada módulo contiene su propio `main.tf`,
`variables.tf`, `outputs.tf` y `versions.tf`. Así se puede explicar un bloque
de infraestructura cada vez y volver luego a `infra/main.tf` para entender cómo
se conectan, sin mezclar Firestore con IAM, Cloud Run y objetos estáticos en un
único fichero largo.

### Mapa de módulos Terraform

```mermaid
flowchart LR
    P[project_services<br/>APIs] --> F[firestore<br/>base + índice]
    P --> A[cloud_run_api<br/>IAM + API]
    F --> A
    P --> W[static_website<br/>bucket + frontend]
    A -->|URL de la API para config.js| W
```

El orden del gráfico coincide con los `depends_on` de [infra/main.tf](infra/main.tf).
Es una guía para leer el código: empieza por las APIs, continúa por los datos,
después por el backend y termina por el sitio estático.

## Guion docente: construir el laboratorio paso a paso

Esta sección está pensada para que el profesor construya el proyecto junto con el alumnado. El ritmo recomendado es: explicar primero una decisión, escribir o revisar un bloque pequeño de código, ejecutarlo y comprobar el resultado antes de continuar. No se trata de pegar el repositorio entero y ejecutarlo al final.

### Paso 0 — Presentar el problema y el contrato

**Qué hacemos:** dibujamos la arquitectura y acordamos el contrato del mensaje: `student_name`, `message`, `category`, `rating`, `created_at` y `updated_at`.

**Por qué:** antes de hablar de servicios, los estudiantes deben saber qué dato persiste y qué dato es estático. `index.html` es un objeto del bucket; un mensaje es un documento que cambia y se consulta.

**Comprobación en clase:** abre [architecture.drawio](docs/architecture.drawio) y pregunta cuál de las cuatro flechas puede llegar directamente a Firestore. La respuesta es: ninguna desde el navegador; solo Cloud Run usa el SDK de Firestore.

### Paso 1 — Crear el esqueleto y el frontend estático

**Qué hacemos:** revisamos `frontend/index.html`, `styles.css` y `app.js`. Se crea primero la interfaz con el formulario, el filtro y tarjetas vacías. Después se copia la configuración local:

```bash
cp frontend/config.example.js frontend/config.js
python -m http.server 8080 --directory frontend
```

**Por qué:** separar interfaz y datos permite enseñar que HTML, CSS y JavaScript no necesitan un servidor de aplicación. También evita exponer credenciales o configuración Firestore al navegador.

**Qué explicar mientras se programa:** la variable `API_BASE_URL` vive en `config.js` porque cambia por entorno; `config.js` contiene solo una URL pública y está en `.gitignore`. Las tarjetas usan `textContent`, no `innerHTML`, para no interpretar como HTML el mensaje de otra persona.

**Resultado esperado:** al abrir <http://localhost:8080> aparece la interfaz y un indicador que avisa de que falta la API o no está disponible.

### Paso 2 — Crear la API mínima antes de la base de datos

**Qué hacemos:** revisamos `backend/app/models.py` y `backend/app/main.py`. Se empieza por `GET /health` y por los modelos Pydantic; después se añaden las rutas CRUD.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Por qué:** `GET /health` distingue un problema de proceso o URL de uno de Firestore. Pydantic convierte el contrato acordado en reglas ejecutables: nombre y mensaje obligatorios, mensaje de hasta 300 caracteres y valoración entre 1 y 5.

**Comprobación en clase:**

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/messages \
  -H "Content-Type: application/json" \
  -d '{"student_name":"Ana","message":"Hola","category":"Cloud","rating":9}'
```

El primer comando devuelve `200`; el segundo devuelve `422`. Pregunta al grupo por qué validar la petición en la API es necesario aunque el formulario también valide.

### Paso 3 — Añadir Firestore con el emulador

**Qué hacemos:** arrancamos primero el emulador y luego conectamos `firestore_service.py` mediante `FIRESTORE_EMULATOR_HOST`.

```bash
gcloud emulators firestore start --host-port=127.0.0.1:8081
```

En otra terminal, dentro de `backend/`:

```bash
source .venv/bin/activate
export FIRESTORE_EMULATOR_HOST=127.0.0.1:8081
uvicorn app.main:app --reload --port 8000
```

**Por qué:** el emulador permite mostrar `collection → document → fields` sin coste ni credenciales. El servicio crea Auto-IDs y delega las fechas en `SERVER_TIMESTAMP`; por ello el reloj del navegador no decide el orden de publicación.

**Comprobación en clase:** crea un mensaje con `curl`, consulta `GET /messages`, modifica solo `rating` con `PATCH` y bórralo con `DELETE`. Explica los códigos `201`, `200`, `204`, `404` y `422` en el momento en que aparecen.

### Paso 4 — Conectar las dos partes

**Qué hacemos:** con frontend en el puerto 8080 y API en el 8000, se prueba publicar, filtrar, editar y eliminar desde el navegador.

**Por qué:** aquí se ve el flujo completo de `fetch()`: el navegador no tiene SDK, ni reglas Firestore, ni credenciales. Solo conoce una API HTTP pública.

**Comprobación en clase:** publica dos mensajes de categorías distintas y filtra por una de ellas. Pide a un estudiante que añada manualmente a un documento el campo opcional `speaker: true`; no hay que alterar los otros documentos. Así se introduce la flexibilidad de esquema sin confundirla con ausencia de validación en la API.

### Paso 5 — Automatizar la comprobación

**Qué hacemos:** leemos `backend/tests/test_api.py` y se ejecutan las pruebas con Firestore falso en memoria.

```bash
cd ..
pytest -q backend/tests
```

**Por qué:** los tests prueban el comportamiento HTTP sin depender del emulador ni de una cuenta de Google Cloud. Esto muestra qué es una prueba unitaria y evita facturas inesperadas durante el desarrollo.

**Comprobación en clase:** cambia de forma temporal el máximo del mensaje o la validación de `rating`, ejecuta la prueba relacionada y observa qué falla. Revierte el cambio después de explicarlo.

### Paso 6 — Preparar un proyecto aislado y Terraform

**Qué hacemos:** se elige un proyecto de prácticas nuevo, una región para Firestore y dos nombres globalmente únicos de bucket. Se autentica Terraform mediante Application Default Credentials, sin claves JSON de cuentas de servicio:

```bash
gcloud auth login
gcloud auth application-default login
terraform version
cd infra
cp terraform.tfvars.example terraform.tfvars
```

Edita `infra/terraform.tfvars` con el `project_id`, `website_bucket` y `source_bucket` del equipo. El segundo bucket es privado y recibe el código comprimido del backend; debe estar en la misma región que Cloud Run. Las rutas hacia `../backend` y `../frontend` ya están definidas en `infra/main.tf`.

**Por qué:** Firestore no permite cambiar de ubicación posteriormente. Application Default Credentials permiten que Terraform se autentique con la identidad del estudiante o docente; una clave JSON no hace falta y no debe entrar en Git. Se usa un proyecto aislado porque el cierre del laboratorio destruye también la base Firestore y sus documentos.

**Comprobación en clase:** cada estudiante anota su `PROJECT_ID`, región, ubicación de Firestore y los dos buckets antes de crear nada. Conviene activar presupuestos y alertas de facturación en el proyecto docente.

### Paso 7 — Leer el plan de infraestructura antes de aplicarlo

**Qué hacemos:** se revisa primero el mapa raíz y después cada módulo antes de crear recursos:

```bash
terraform init
terraform fmt -check
terraform validate
```

Antes de generar un plan, se preparan las dependencias que viajarán dentro del
archivo de Cloud Run. Se usan ruedas Linux x86_64 aunque el equipo local sea un
Mac, porque ese es el sistema donde se ejecutará el servicio:

```bash
cd ../backend
python -m pip install --upgrade --target vendor \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version 3.12 \
  --only-binary=:all: \
  -r requirements.txt
cd ../infra
```

**Qué explicar mientras se programa:**

- `versions.tf` fija los proveedores Google, Google Beta y Archive. Google Beta se usa únicamente para el despliegue de Cloud Run desde código fuente.
- `infra/main.tf` es el mapa: llama los módulos en orden y hace visible que APIs → Firestore → API → frontend es la secuencia del laboratorio.
- `infra/modules/project_services/` habilita las APIs necesarias; `infra/modules/firestore/` crea la base y el índice; `infra/modules/cloud_run_api/` reúne el backend, IAM y el bucket privado; `infra/modules/static_website/` publica HTML, CSS, JavaScript y `config.js`.
- `infra/modules/cloud_run_api/main.tf` usa `archive_file` para empaquetar `../backend` y sus dependencias `vendor/` en un `.tar.gz`; Terraform sube ese fichero al bucket privado y Cloud Run lo ejecuta sobre el runtime Python 3.12. No hay un script de build ni un `gcloud run deploy` oculto.
- `infra/modules/static_website/main.tf` genera el `config.js` del frontend con la URL que entrega el módulo de Cloud Run. Por eso el navegador no necesita conocer Firestore.
- `infra/outputs.tf` expone las URLs que se usarán al final de la práctica.

**Resultado esperado:** `terraform init` descarga proveedores y `terraform validate` termina con `Success! The configuration is valid.` No se crea todavía ningún recurso.

### Paso 8 — Planificar y crear los recursos

**Qué hacemos:** se pide a Terraform una vista previa y, tras leerla, se aplica exactamente ese plan:

```bash
terraform plan -out=tfplan
terraform apply tfplan
```

**Por qué:** `plan` hace visible qué se creará antes de gastar recursos. `apply` guarda en `terraform.tfstate` qué recursos gestiona el laboratorio; ese state es lo que permite que `terraform destroy` los encuentre al final.

**Qué observar durante el apply:**

- Se habilitan las APIs necesarias, sin usar scripts shell.
- Se crea la base Firestore Native Mode y el índice compuesto `category + created_at`.
- Cloud Run recibe el backend como código fuente, escala de 0 a 2 instancias y usa la cuenta de servicio con `roles/datastore.user`.
- Se publica el frontend y Terraform crea su `config.js` con la URL de la API.
- `allUsers` en Cloud Run y Cloud Storage es una elección solo docente. CORS no es autenticación.

**Comprobación en clase:**

```bash
terraform output website_url
terraform output api_url
```

Abre `website_url`, publica un mensaje y revísalo en Firestore Database. La primera creación del índice puede tardar unos minutos.

### Paso 9 — Realizar la actividad práctica desplegada

**Qué hacemos:** desde la URL del frontend, cada estudiante publica dos mensajes, filtra por categoría, actualiza un mensaje y elimina otro. Después se inspeccionan el servicio Cloud Run, la cuenta de servicio, los objetos del bucket y los documentos Firestore desde la consola.

**Por qué:** el alumnado enlaza lo escrito en código con cada recurso real. La API es pública en este laboratorio, pero la conexión backend → Firestore queda protegida por IAM.

**Preguntas para cerrar la parte técnica:**

1. ¿Qué ocurriría si el frontend intentase llamar a Firestore directamente?
2. ¿Por qué hay un índice adicional al filtrar por categoría y ordenar por fecha?
3. ¿Qué mecanismos de autenticación, autorización y rate limiting serían necesarios en producción?

### Paso 10 — Borrar todos los recursos de la práctica

**Qué hacemos:** al terminar, y solo en el proyecto aislado de la práctica, se ejecuta:

```bash
terraform destroy -var-file=terraform.tfvars
```

Terraform solicitará confirmación. Escribe `yes` solo después de revisar el plan de destrucción.

**Por qué:** este comando usa `terraform.tfstate` para eliminar exactamente la infraestructura que creó: Cloud Run, ambos buckets y sus objetos, la cuenta de servicio y su binding IAM, el índice y Firestore. La base Firestore se ha configurado expresamente con `deletion_policy = "DELETE"` para que también se borren los documentos de la actividad.

> **Advertencia docente:** `terraform destroy` borra datos Firestore. Ejecuta esta práctica únicamente en un proyecto nuevo o aislado. Las APIs permanecen habilitadas para no interrumpir otros recursos del proyecto.

## Requisitos previos

- Una cuenta de Google Cloud con un proyecto y permisos para crear los recursos indicados.
- [Google Cloud CLI](https://cloud.google.com/sdk/docs/install) autenticado (`gcloud auth login`).
- [Terraform](https://developer.hashicorp.com/terraform/install) 1.5 o superior.
- Python 3.12 (o una versión compatible para el trabajo local).
- Un navegador moderno.

Terraform habilita las APIs de Cloud Run, Cloud Firestore, Cloud Storage e IAM.

> La ubicación de Firestore no se puede cambiar después de crear la base. Antes de continuar, elige una región compatible y revisa la política de costes de tu proyecto.

## Ejecución local

### 1. Configurar variables

```bash
cp frontend/config.example.js frontend/config.js
```

`frontend/config.js` está excluido de Git porque cambia entre entornos. Para desarrollo local conserva `http://localhost:8000`; Terraform genera la versión de producción directamente en el bucket.

### 2. Arrancar Firestore Emulator (recomendado)

En una terminal:

```bash
gcloud emulators firestore start --host-port=127.0.0.1:8081
```

En otra terminal:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export FIRESTORE_EMULATOR_HOST=127.0.0.1:8081
uvicorn app.main:app --reload --port 8000
```

El cliente `google-cloud-firestore` detecta `FIRESTORE_EMULATOR_HOST`; no necesita cuenta ni credenciales para el emulador. Si no se usa el emulador, configura credenciales de desarrollo con `gcloud auth application-default login` y una base Firestore ya creada.

En una tercera terminal, desde la raíz del repositorio:

```bash
python -m http.server 8080 --directory frontend
```

Abre <http://localhost:8080>. No hay npm, bundler ni proceso de build.

### Pruebas automáticas

Con el entorno virtual activo:

```bash
pytest -q backend/tests
```

Las pruebas reemplazan Firestore por un objeto en memoria; no requieren proyecto, emulador ni credenciales.

## Despliegue en Google Cloud

Todo el despliegue se realiza mediante Terraform; no hay scripts `gcloud` de infraestructura ni despliegues manuales. La única preparación local es autenticar Application Default Credentials y rellenar `terraform.tfvars`.

```bash
gcloud auth application-default login
cd backend
python -m pip install --upgrade --target vendor \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version 3.12 \
  --only-binary=:all: \
  -r requirements.txt
cd infra
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform validate
terraform plan -out=tfplan
terraform apply tfplan
terraform output website_url
```

Cloud Run recibe un archivo `.tar.gz` autocontenido creado por el proveedor `archive`: incluye el código Python y `backend/vendor/` con dependencias Linux x86_64. Este modo preempaquetado no ejecuta `pip install` ni Cloud Build; Cloud Run monta el archivo sobre una imagen base oficial de Python 3.12. Terraform también sube el frontend y genera el `config.js` de producción con la URL resultante de Cloud Run.

El endpoint HTTPS de objeto es el camino más sencillo para este laboratorio. Cloud Storage admite configuración de sitio estático, pero su endpoint clásico de hosting no es equivalente a Firebase Hosting: para dominios personalizados no ofrece HTTPS nativo por sí solo. Un sitio público real necesitaría, por ejemplo, un balanceador HTTPS/CDN o un servicio de hosting especializado.

### Índice Firestore

La consulta que filtra `category` y ordena por `created_at` necesita un índice compuesto. El recurso `google_firestore_index.messages_by_category_and_created_at` de [infra/modules/firestore/main.tf](infra/modules/firestore/main.tf) lo declara y Terraform espera a que Google Cloud acepte su creación. El estado del índice puede tardar unos minutos en ser `Ready`.

## Probar la API manualmente

Después de desplegar, sustituye la URL:

```bash
export API_URL="https://TU_SERVICIO-xxxxx.REGION.run.app"

curl "$API_URL/health"

curl -X POST "$API_URL/messages" \
  -H "Content-Type: application/json" \
  -d '{"student_name":"Valentin","message":"Aprendiendo NoSQL","category":"Cloud","rating":5}'

curl "$API_URL/messages?category=Cloud&limit=20"
curl "$API_URL/messages/ID_DEL_DOCUMENTO"

curl -X PATCH "$API_URL/messages/ID_DEL_DOCUMENTO" \
  -H "Content-Type: application/json" \
  -d '{"rating":4,"message":"Mensaje actualizado"}'

curl -X DELETE "$API_URL/messages/ID_DEL_DOCUMENTO" -i
```

La API devuelve `422` para datos inválidos, `404` para documentos ausentes y errores con la forma `{"error":{"code":"...","message":"..."}}`.

## Seguridad y límites deliberados

- Para que un sitio estático público pueda llamar a la API, Cloud Run permite invocaciones sin autenticar en este laboratorio. Por tanto, **las operaciones de escritura y borrado son públicas**.
- CORS solo indica qué orígenes puede aceptar un navegador: **no es autenticación ni autorización**.
- IAM protege la conexión Cloud Run → Firestore. No protege a una persona anónima que llama a la API pública.
- La cuenta de servicio no se descarga, no se incorpora al frontend y no se usan claves JSON. Cloud Run proporciona Application Default Credentials automáticamente.
- En producción habría que añadir identidad de usuarios, autorización por recurso, protección antiabuso/rate limiting, auditoría, validación más específica y una política de datos.

## Coste y limpieza

Cloud Run escala a cero y se limita a dos instancias. Aun así, Firestore, almacenamiento, operaciones, salida de red y compilaciones pueden tener coste; consulta siempre los precios vigentes y configura presupuestos. La ubicación de Firestore es permanente.

La limpieza única y soportada es:

```bash
terraform destroy -var-file=terraform.tfvars
```

Terraform muestra antes el plan de destrucción y exige confirmar `yes`. Borra Cloud Run, el archivo fuente, los dos buckets con su contenido, la cuenta de servicio, su IAM, el índice y la base Firestore con los documentos de clase. Las APIs habilitadas se conservan de forma deliberada para no afectar a otros recursos del proyecto.

## Documentación adicional

- [Guion práctico para estudiantes](docs/student-lab.md)
- [Firestore explicado](docs/firestore-explained.md)
- [Problemas frecuentes](docs/troubleshooting.md)
- [Cloud Storage static website hosting](https://cloud.google.com/storage/docs/hosting-static-website)
- [Cloud Run: deploy from source](https://cloud.google.com/run/docs/deploying-source-code)
- [Firestore Native Mode](https://cloud.google.com/firestore/docs/create-database-server-client-library)
- [Firestore indexes](https://cloud.google.com/firestore/docs/query-data/indexing)
- [Service accounts for Cloud Run](https://cloud.google.com/run/docs/configuring/services/service-identity)
