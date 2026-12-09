# Práctica 4 — Búsqueda semántica con BigQuery

## Objetivo

Vamos a cargar fragmentos de documentos en BigQuery, generar sus embeddings y hacer preguntas en SQL para encontrar los textos más relacionados.

```text
Documento → chunks → embeddings guardados en BigQuery
Pregunta  → embedding → comparación → fragmentos relacionados
```

El modelo de embeddings **no redacta una respuesta**: devuelve vectores. La consulta recupera fragmentos para que puedas leerlos y comprobar su fuente.

## 1. Preparar Google Cloud

Necesitas un proyecto con facturación activa y permisos para usar BigQuery y Vertex AI. Si el proyecto es compartido, pide ayuda al docente para los permisos. Las consultas y las llamadas a Gemini pueden generar costes.

1. En [Google Cloud Console](https://console.cloud.google.com/), selecciona tu proyecto y anota su **ID**.
2. Habilita las APIs de **BigQuery**, **BigQuery Connection** y **Vertex AI**.
3. En BigQuery, crea un dataset llamado `practica_embeddings` en la región **`europe-west1`**.
4. Crea una conexión de tipo **Cloud Resource** llamada `practica_vertex`, también en `europe-west1`.
5. En los detalles de la conexión, copia su cuenta de servicio. Concédele el rol **Vertex AI User** (`roles/aiplatform.user`) o pide al administrador que lo haga.
6. En el editor de BigQuery, selecciona `europe-west1` como ubicación de las consultas.

Si ya tienes un dataset de la práctica en otra región, su ubicación no puede cambiarse: utiliza uno nuevo en `europe-west1` y adapta su nombre en `.env` y en los SQL.

**Teoría:** la conexión utiliza una cuenta de servicio como identidad para que BigQuery pueda llamar a Vertex AI. El modelo ya está disponible en Google Cloud; no lo entrenamos ni lo desplegamos.

## 2. Preparar la terminal

Abre una terminal en la carpeta `NoSql_day2/practica_cuenta_propia/practica_4` y ejecuta:

```bash
gcloud auth login
gcloud config set project ID_DE_TU_PROYECTO
gcloud auth application-default login
gcloud auth application-default set-quota-project ID_DE_TU_PROYECTO

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Sustituye `ID_DE_TU_PROYECTO` por tu ID. En Windows PowerShell, activa el entorno con `.venv\Scripts\Activate.ps1`.

Si todavía no tienes un archivo `.env` en esta carpeta, créalo así:

```bash
cp .env.example .env
```

Edita `.env` con tus datos:

```dotenv
GOOGLE_CLOUD_PROJECT=ID_DE_TU_PROYECTO
GOOGLE_CLOUD_LOCATION=europe-west1
BIGQUERY_DATASET=practica_embeddings
```

No copies encima de un `.env` que ya tengas configurado. Las variables exportadas en la terminal tienen prioridad sobre `.env`. No compartas credenciales, claves ni documentos privados.

**Teoría:** las credenciales de aplicación identifican a tu usuario para cargar los datos; `.env` indica al programa qué proyecto y región debe usar.

## 3. Crear tablas y modelo

En el editor de BigQuery:

1. Abre `sql/01_crear_tablas.sql`, copia su contenido y ejecútalo.
2. Abre `sql/02_crear_modelo.sql`, copia su contenido y ejecútalo.

Antes de ejecutar **cada archivo SQL de la práctica**, revisa el identificador de proyecto que aparece en las rutas y cámbialo por el tuyo. Los archivos pueden contener `TU_PROYECTO` o el ID utilizado en un ejemplo anterior. Si elegiste otro nombre de dataset o conexión, actualízalo también. Ejecuta las consultas en `europe-west1`.

**Comprueba:** en el dataset aparecen `chunks_originales`, `chunks_embeddings`, `intentos_embeddings` y `modelo_embeddings`.

**Teoría:** `chunks_originales` guardará el texto; `chunks_embeddings` guardará el texto y su vector. El modelo remoto conecta BigQuery con `gemini-embedding-001`.

## 4. Preparar los fragmentos

Elige una de estas opciones desde la terminal, con el entorno virtual activo.

**Opción A: textos de ejemplo incluidos**

```bash
python scripts/preparar_pdf.py --ejemplos
```

**Opción B: tu propio PDF**

Coloca un PDF con texto seleccionable en `datos/documentos/` y sustituye `mi_documento.pdf` por su nombre:

```bash
python scripts/preparar_pdf.py --pdf "datos/documentos/mi_documento.pdf"
```

El programa mostrará la ruta del archivo `chunks.jsonl` creado en `resultados/`. **Copia esa ruta** y abre el archivo: cada línea contiene un fragmento, su documento y su página si procede de un PDF.

Si una página no tiene texto extraíble, se omite y aparece un aviso. Un PDF escaneado normalmente necesita OCR, que esta práctica no incluye. Usa solo documentos cuyo procesamiento tengas autorizado.

**Teoría:** un *chunk* es un fragmento del documento. Por defecto usamos unas 100 palabras con 20 palabras de solapamiento para conservar contexto. Estas palabras no son necesariamente los tokens reales de Gemini.

## 5. Cargar los chunks en BigQuery

Sustituye la ruta por la que mostró el paso anterior:

```bash
python scripts/cargar_chunks.py --archivo "PEGA_AQUI_LA_RUTA_A_CHUNKS.jsonl"
```

En BigQuery, abre `sql/04_explorar_datos.sql`, adapta el ID del proyecto y ejecuta el primer bloque para ver los fragmentos cargados.

**Teoría:** cada fila de `chunks_originales` es un fragmento. Los campos `documento` y `pagina` permiten saber de dónde procede cuando aparezca en una búsqueda. Repetir la carga del mismo JSONL no añade de nuevo los mismos IDs.

## 6. Generar los embeddings

En BigQuery, abre `sql/03_generar_embeddings.sql`, adapta el proyecto y ejecuta el script completo. Después ejecuta los bloques de cobertura y diagnóstico de `sql/04_explorar_datos.sql`.

**Comprueba:** los chunks procesados aparecen en `chunks_embeddings` con **768 dimensiones**. Revisa también `intentos_embeddings`: una consulta terminada puede tener errores en alguna fila. Cada ejecución procesa hasta 100 chunks pendientes; para más información sobre fallos y reintentos, consulta el [README completo](README.md).

**Teoría:** cada embedding es una lista de números que representa un chunk completo. Los documentos se procesan con `RETRIEVAL_DOCUMENT` y se guardan para reutilizarlos en las preguntas.

## 7. Hacer una pregunta

Abre `sql/05_busqueda_semantica.sql` en BigQuery, adapta el proyecto y cambia la primera línea por tu pregunta. Por ejemplo:

```sql
DECLARE pregunta STRING DEFAULT '¿Dónde puedo guardar fotografías y archivos?';
```

Ejecuta **todo el script**. Verás hasta cinco fragmentos con su documento, página, texto y puntuación. Prueba después otra pregunta; si has cargado tu PDF, formula una relacionada con su contenido.

**Teoría:** la consulta crea un embedding para la pregunta con `RETRIEVAL_QUERY` y lo compara con los vectores guardados usando distancia coseno. **Una distancia menor indica mayor cercanía vectorial.** No se vuelven a generar todos los embeddings de los documentos.

## 8. Comprueba lo aprendido

Anota brevemente:

1. Un ejemplo de chunk y el documento del que procede.
2. Una pregunta, los dos primeros fragmentos obtenidos y si realmente contienen información útil.
3. Qué diferencia hay entre el embedding de un documento y el de una pregunta.
4. Qué devuelve el buscador cuando preguntas por un tema que no está en los documentos.

La búsqueda devuelve los fragmentos más cercanos disponibles, aunque ninguno contenga la respuesta. La similitud no es un porcentaje de certeza. Para incidencias y limpieza de los recursos de prácticas, consulta el [README completo](README.md).
