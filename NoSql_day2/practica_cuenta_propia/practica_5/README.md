# Práctica 5 — RAG con Cloud Storage, BigQuery y OpenAI

Guía del profesor para preparar, probar y explicar el laboratorio. El recorrido del alumnado está en [README_ALUMNOS.md](README_ALUMNOS.md). Es un primer boceto funcional: antes de darlo en clase, realiza la prueba completa en tu propio proyecto y revisa las cuotas y las funciones disponibles en tu ubicación.

## Objetivo y arquitectura

El alumno sube documentos a Cloud Storage, genera fragmentos y vectores con BigQuery y plantea preguntas a un modelo de OpenAI usando los fragmentos recuperados. No hace falta web ni servidor propio.

```text
INGESTA: PDF/TXT → Cloud Storage → texto y chunks en BigQuery
                                → Gemini embeddings → tabla BigQuery

PREGUNTA: Python → embedding de la pregunta en BigQuery → VECTOR_SEARCH
                 → texto y citas de los chunks → OpenAI → respuesta
```

`gemini-embedding-001` crea los vectores tanto del corpus como de las preguntas, con 768 dimensiones y tareas `RETRIEVAL_DOCUMENT` y `RETRIEVAL_QUERY`. El modelo de OpenAI solo recibe texto y redacta la respuesta: no compara los vectores. La búsqueda y la respuesta son fases distintas; `--solo-buscar` permite observar la primera.

## Arquitectura detallada: qué ocurre y cómo lo hemos construido

La práctica tiene una preparación inicial y dos recorridos independientes: **ingesta**, que prepara los documentos para buscarlos, y **consulta**, que se ejecuta cada vez que hacemos una pregunta. El programa Python coordina las operaciones; los documentos originales permanecen en Cloud Storage y los fragmentos y vectores se guardan en BigQuery.

```mermaid
flowchart TD
    T[Terraform] --> S[Cloud Storage: bucket]
    T --> B[BigQuery: dataset y conexión]
    T --> P[Permisos y APIs]
    D[PDF y TXT locales] --> I[Python: ingestar.py]
    I --> S
    S -->|PDF| DA[BigQuery y Document AI: extracción y chunks]
    S -->|TXT: lectura por Python| TX[BigQuery: división en bloques]
    DA --> ST[Tabla temporal de carga]
    TX --> ST
    ST --> E[Modelo remoto de embeddings de Google]
    E --> V[BigQuery: chunks_embeddings]
    Q[Pregunta del usuario] --> R[Python: preguntar.py]
    R --> QE[BigQuery: embedding de la pregunta]
    QE --> VS[BigQuery: VECTOR_SEARCH]
    V --> VS
    VS --> C[Texto de los fragmentos y sus fuentes]
    C --> O[OpenAI: generación de respuesta]
    O --> A[Respuesta con referencias]
```

### A. Preparación: infraestructura y configuración

1. **Terraform habilita los servicios** en el proyecto mediante el módulo `infraestructura/modules/servicios`. Entre ellos están BigQuery, Cloud Storage, la API de conexiones de BigQuery, Vertex AI y Document AI.
2. **El módulo de almacenamiento crea un bucket** privado en la ubicación configurada. Ahí vivirán los archivos originales, organizados bajo los prefijos `txt/` y `pdf/`.
3. **El módulo de BigQuery crea un dataset y una conexión de tipo Cloud Resource.** El dataset alojará la tabla y el modelo remoto. La conexión tiene una cuenta de servicio propia, con permisos para leer los objetos del bucket, usar el servicio de embeddings y procesar documentos.
4. **Terraform muestra los outputs** con los nombres del bucket, dataset y conexión. Esos valores se copian al archivo local `.env`, que leen los scripts. Las credenciales de Google se obtienen mediante Application Default Credentials; la clave de OpenAI se configura por separado en `.env`.

El modelo remoto y la tabla de resultados **no los crea Terraform**: los crea `ingestar.py` al iniciarse si todavía no existen. `CREATE MODEL IF NOT EXISTS` tampoco actualiza un modelo preexistente: en un dataset reutilizado hay que comprobar que apunta al modelo y la conexión previstos. El estado de Terraform describe sus recursos de infraestructura; no es el almacén de documentos ni de embeddings.

### B. Primera fase del RAG: ingesta e indexación

La ingesta se ejecuta al añadir o actualizar documentos. El flujo implementado en [scripts/ingestar.py](scripts/ingestar.py) procesa los archivos uno a uno:

1. **Validación y subida.** Comprueba que cada ruta local existe y termina en `.txt` o `.pdf`. Después sube el archivo al bucket y obtiene su URI y su número de generación, que identifica la versión del objeto en Cloud Storage.
2. **Extracción y división.** La ruta depende del formato:
   - **TXT:** Python descarga la versión recién subida y la decodifica como UTF-8. Envía el texto a una consulta parametrizada de BigQuery, que normaliza espacios y lo divide en bloques consecutivos de 200 palabras. Esta división no respeta necesariamente párrafos y no utiliza solapamiento.
   - **PDF:** una consulta de BigQuery localiza el objeto mediante `OBJ.LIST` y lo pasa a `AI.CHUNK_DOCUMENT`, que utiliza Document AI para extraer y dividir el contenido. El tamaño objetivo es de 400 tokens; también devuelve las páginas y el estado. Python recibe los fragmentos y comprueba la generación del archivo.
3. **Preparación en BigQuery.** Python carga los fragmentos y sus metadatos en una tabla de staging con un nombre único. Aunque el troceado se realiza mediante consultas de BigQuery, Python participa en la lectura del TXT y en el traslado de los fragmentos a esta tabla.
4. **Generación de embeddings.** BigQuery ejecuta `AI.GENERATE_EMBEDDING` sobre el modelo remoto `modelo_embeddings`, que referencia a `gemini-embedding-001`. Cada fragmento se envía al modelo con la tarea `RETRIEVAL_DOCUMENT` y se obtiene un vector de 768 dimensiones. El modelo remoto es una referencia al servicio de Google, no un modelo entrenado en esta práctica.
5. **Comprobación y publicación.** El SQL comprueba que todos los vectores tengan el estado esperado, 768 dimensiones y que el texto no se haya truncado. Si la comprobación pasa, una transacción sustituye los fragmentos anteriores de esa URI por los nuevos. Por último, el script intenta eliminar la tabla de staging tanto si la operación tiene éxito como si falla.

En la práctica, la tokenización del modelo de embeddings ocurre dentro del servicio al generar el vector. El código **no guarda una lista de tokens ni ejecuta una tokenización explícita**: para TXT usa 200 palabras como aproximación; para PDF solicita chunks con un tamaño objetivo expresado en tokens. Los resultados incluyen estadísticas que permiten detectar truncamiento.

El resultado consultable queda en `chunks_embeddings`, una fila por fragmento:

| Columna | Qué representa |
| --- | --- |
| `uri` y `generation` | Documento de Cloud Storage y versión procesada. |
| `chunk_id` | Número del fragmento dentro del documento. |
| `pagina_inicio` y `pagina_fin` | Páginas de origen en PDF; son `NULL` para TXT. |
| `content` | Texto legible que puede enviarse como contexto. |
| `embedding` | Vector de 768 números, almacenado como `ARRAY<FLOAT64>`. |
| `modelo` y `procesado` | Modelo utilizado y fecha de procesamiento. |

La URI permite identificar la fuente, y `generation` ayuda a detectar desajustes entre el archivo actual y los vectores almacenados. Si falla la preparación de una nueva versión después de subir el archivo, la tabla conserva los vectores anteriores, pero el objeto actual del bucket puede haber cambiado. La publicación se hace por documento, no como una transacción única para todos los archivos de una ejecución.

### C. Segunda fase del RAG: pregunta, recuperación y respuesta

Una vez ingeridos los documentos, [scripts/preguntar.py](scripts/preguntar.py) realiza este recorrido por cada pregunta:

1. **Recibe la pregunta y la configuración.** El usuario escribe una pregunta y puede elegir `--top-k`, que por defecto vale 3. El script comprueba sus parámetros y conecta con BigQuery.
2. **Vectoriza la pregunta.** BigQuery llama al mismo modelo remoto, con 768 dimensiones y la tarea `RETRIEVAL_QUERY`. El texto de la pregunta se pasa como parámetro SQL. El script comprueba el estado, la dimensión y el truncamiento antes de buscar.
3. **Busca en BigQuery.** `VECTOR_SEARCH` compara el vector de la pregunta con los embeddings de `chunks_embeddings` mediante distancia coseno. La práctica solicita búsqueda exacta por fuerza bruta y recupera hasta `top_k` fragmentos, ordenados por distancia ascendente. No existe un índice vectorial en esta implementación.
4. **Muestra las fuentes recuperadas.** Python recibe el texto, la URI, las páginas cuando existen, el identificador de fragmento y la distancia. Los imprime para poder revisar qué información se ha recuperado. Con `--solo-buscar`, termina aquí y no llama a OpenAI.
5. **Genera la respuesta.** Python construye el contexto con los fragmentos y sus etiquetas numeradas y llama a la Responses API de OpenAI. La petición contiene la pregunta, el texto recuperado y una instrucción para responder usando ese contexto y citar las fuentes. OpenAI no accede directamente al bucket ni a BigQuery y no recibe los vectores en este flujo.
6. **Presenta el resultado.** El script imprime la respuesta del modelo debajo de los fragmentos mostrados previamente. Las referencias `[1]`, `[2]`, etc., corresponden a esas etiquetas; el código no verifica automáticamente que la respuesta esté respaldada por ellas.

Por ejemplo, ante «¿Quién imparte Terraform el jueves y qué hay de primer plato ese día?», la respuesta necesita información de `jueves.txt` y `menu_semanal.txt`. El resultado depende de que ambos fragmentos aparezcan entre los recuperados: conviene mirar primero las fuentes, porque una respuesta puede ser incompleta aunque el modelo redacte con seguridad.

### D. Responsabilidad de cada componente

| Componente | Dónde interviene | Qué aporta |
| --- | --- | --- |
| Terraform | Preparación | Crea y configura recursos y permisos de la práctica. |
| Cloud Storage | Ingesta | Conserva los archivos PDF y TXT originales. |
| Document AI | Ingesta de PDF | Extrae la estructura del documento para producir fragmentos con páginas. |
| BigQuery | Ingesta y consulta | Divide TXT, invoca el modelo remoto, almacena los resultados y ejecuta la búsqueda vectorial. |
| Modelo de embeddings de Google | Ingesta y consulta | Representa fragmentos y preguntas en el mismo espacio vectorial. |
| Python | Ambos recorridos | Coordina los servicios, valida resultados y construye el contexto. |
| OpenAI | Respuesta | Redacta una respuesta a partir de la pregunta y los fragmentos proporcionados. |

Esta arquitectura es un **boceto de laboratorio**. Se ha validado la configuración de Terraform y la sintaxis de Python, pero queda pendiente la prueba completa con un proyecto de Google Cloud, Document AI y la API de OpenAI. Las consultas y las citas deben comprobarse con los documentos reales antes de utilizar el ejercicio en clase.

## Contenido

| Ruta | Función |
| --- | --- |
| `infraestructura/` | Terraform y módulos de servicios, almacenamiento y BigQuery. |
| `scripts/ingestar.py` | Sube originales, fragmenta y genera vectores. |
| `scripts/preguntar.py` | Busca los chunks y llama a OpenAI. |
| `scripts/comun.py` | Configuración y consultas compartidas. |
| `datos/ejemplos/` | Cinco horarios, un menú semanal, doce portfolios de profesores y un plan de estudios; todo ficticio y en TXT. |
| `datos/documentos/` | Ubicación opcional para PDFs y TXT propios; ignorada por Git. |
| `.env.example` | Valores para los scripts y nombre de la variable de la clave. |

## 1. Preparar cuentas y permisos

Necesitas Terraform 1.5 o superior, Python 3.10+, Google Cloud CLI, un proyecto de Google Cloud con facturación activa y una clave de la **API de OpenAI** con acceso al modelo configurado. La suscripción de ChatGPT no sustituye la facturación de la API. Las pruebas requieren red y pueden generar costes por Cloud Storage, BigQuery, Document AI, Vertex AI y OpenAI. Utiliza datos ficticios o autorizados; los fragmentos seleccionados salen de Google Cloud hacia OpenAI.

Para crear infraestructura, la identidad de Terraform necesita habilitar APIs, crear bucket, dataset y conexión y modificar IAM del proyecto y del bucket. La identidad que ejecuta los scripts necesita crear trabajos y leer/escribir tablas en el dataset, subir objetos al bucket y usar la conexión (`roles/bigquery.connectionUser`); para crear el modelo y procesar PDF puede necesitar permisos adicionales. La cuenta de servicio de la conexión es distinta: Terraform le concede `aiplatform.user`, `documentai.editor` y `storage.objectViewer` sobre el bucket. El rol de Document AI permite crear el procesador administrado: en un entorno real conviene revisarlo y limitarlo tras su creación. No se asignan permisos al usuario que ejecuta los scripts automáticamente.

Desde la raíz del repositorio:

```bash
cd NoSql_day2/practica_cuenta_propia/practica_5
gcloud auth login
gcloud auth application-default login
gcloud config set project TU_PROJECT_ID
gcloud auth application-default set-quota-project TU_PROJECT_ID
```

Sustituye `TU_PROJECT_ID` por el ID, no por el nombre visible. Las credenciales de Application Default Credentials son las que usarán Terraform y Python.

## 2. Infraestructura con Terraform

```bash
cd infraestructura
cp terraform.tfvars.example terraform.tfvars
```

Edita `terraform.tfvars`: indica `project_id` y un `bucket_name` globalmente único. Mantén `location = "EU"` para esta prueba. Dataset, conexión, consultas y bucket deben estar en ubicaciones compatibles; consulta la disponibilidad del modelo y Document AI antes de cambiarla. Usa IDs propios y un proyecto de laboratorio: Terraform gestiona estos recursos y concede permisos IAM.

```bash
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan
terraform apply
terraform output
cd ..
```

Examina el plan antes de aceptar. Copia los outputs para configurar `.env`. Se habilitan APIs sin deshabilitarlas al destruir. El bucket no es público, tiene acceso uniforme y no se vacía automáticamente; el dataset tampoco elimina sus tablas automáticamente. El estado local de Terraform puede contener información sensible y no debe subirse al repositorio.

## 3. Configurar el entorno Python

Desde `practica_5`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

En Windows PowerShell, activa con `.venv\Scripts\Activate.ps1`. Edita `.env`: `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, `GCS_BUCKET`, `BIGQUERY_DATASET` y `BIGQUERY_CONNECTION` deben coincidir con `terraform output`. Añade `OPENAI_API_KEY` y comprueba que `OPENAI_MODEL` corresponde a un modelo accesible por tu cuenta. Las variables ya exportadas en la terminal prevalecen sobre `.env`. No compartas la clave ni subas `.env` o `terraform.tfvars`.

## 4. Ingesta inicial y verificación

```bash
python scripts/ingestar.py datos/ejemplos/*.txt
```

El comodín incluye todos los TXT de ejemplo: horarios, menú, portfolios y plan de estudios. Si ya ingeriste los seis documentos iniciales y solo quieres incorporar los nuevos perfiles y el plan, ejecuta en su lugar:

```bash
python scripts/ingestar.py datos/ejemplos/profesor*.txt datos/ejemplos/plan_estudios_master.txt
```

Los comandos con comodines anteriores son para Bash o Zsh. En PowerShell, para cargar todos los TXT utiliza:

```powershell
$archivos = Get-ChildItem datos/ejemplos/*.txt | ForEach-Object { $_.FullName }
python scripts/ingestar.py $archivos
```

Volver a ingerir un archivo lo sube de nuevo y regenera sus embeddings, lo que puede generar costes. El plan de estudios es extenso y se dividirá en varios chunks; los portfolios y las entidades mencionadas son ficticios.

Cada archivo se sube a `gs://BUCKET/txt/NOMBRE` o `pdf/NOMBRE`. El script crea el modelo remoto y la tabla `chunks_embeddings` si no existen. En TXT lee la versión recién subida en UTF-8 y BigQuery agrupa el texto en bloques de 200 palabras; esto **no equivale a 200 tokens**. El PDF se procesa desde Storage mediante `AI.CHUNK_DOCUMENT` y Document AI, con tamaño objetivo de 400 tokens y referencias de páginas. No se utiliza ese parser para TXT. La ejecución comprueba errores, dimensiones y truncamiento de los embeddings antes de sustituir en una transacción los chunks anteriores de la misma URI. La tabla temporal de carga se elimina incluso si falla el paso posterior.

Prueba también un PDF pequeño, de texto y autorizado:

```bash
python scripts/ingestar.py "datos/documentos/tu_documento.pdf"
```

El primer PDF puede tardar más porque BigQuery crea el procesador de Document AI. Si hay un error o ningún texto, inspecciona el PDF, permisos y ubicación. Un mismo nombre en la misma carpeta del bucket es la identidad del documento: subir otro archivo con ese nombre reemplaza el objeto actual y, si termina la generación, reemplaza sus chunks. Si la ingesta falla tras la subida, la tabla conserva los vectores antiguos pero el bucket puede contener la versión nueva: corrige el error y vuelve a ingerir; la columna `generation` permite detectarlo. El boceto no sincroniza borrados del bucket ni ejecuta ingestas automáticas; evita ejecuciones concurrentes sobre la misma URI.

En BigQuery Console, abre el dataset y ejecuta esta consulta sustituyendo el proyecto y dataset:

```sql
SELECT uri, generation, chunk_id, pagina_inicio, pagina_fin,
       ARRAY_LENGTH(embedding) AS dimensiones, content
FROM `TU_PROJECT_ID.practica_5_rag.chunks_embeddings`
ORDER BY uri, chunk_id;
```

Espera 768 dimensiones y texto legible. La tabla conserva el contenido y el vector; el vector solo no sirve como contexto legible. Para auditar una carga, compara `generation` con la versión del objeto en Storage. Cada consulta de embeddings puede fallar por cuota aunque el job SQL haya terminado: el script valida la salida y no publica una versión parcial.

## 5. Recuperar y responder

Primero observa los resultados sin enviar fragmentos a OpenAI:

```bash
python scripts/preguntar.py "¿Qué clases hay el viernes por la mañana?" --solo-buscar
```

Comprueba que se recupera `viernes.txt` con las asignaturas de la mañana. La distancia coseno más baja significa mayor similitud; no es una probabilidad. El `top_k` siempre devuelve los vecinos disponibles aunque sean poco relevantes: en este boceto no hay umbral de confianza calibrado.

Después ejecuta el RAG completo:

```bash
python scripts/preguntar.py "¿Qué clases hay el viernes por la mañana?"
python scripts/preguntar.py "¿Quién imparte Terraform el jueves y qué hay de primer plato ese día?"
python scripts/preguntar.py "¿Dónde ha trabajado Marta Sánchez y qué práctica de Terraform propone el plan de estudios?" --top-k 8
python scripts/preguntar.py "¿Cuál es la política de vacaciones?" --top-k 3
```

La primera debe citar el horario del viernes. En la segunda, comprueba que recupere tanto `jueves.txt` como `menu_semanal.txt`: la profesora es Marta Sánchez y los primeros son crema de zanahoria o ensalada de garbanzos. En la tercera, busca evidencias tanto en `profesora_marta_sanchez.txt` como en `plan_estudios_master.txt`; aumentar `top_k` puede ayudar a recuperar documentos distintos, pero no lo garantiza. En la pregunta sobre vacaciones, el modelo debería reconocer que no dispone de la información. Comprueba las citas frente al texto mostrado: son generadas por el modelo y no se verifican automáticamente. La instrucción de ignorar indicaciones incluidas en documentos ayuda, pero no garantiza protección frente a instrucciones maliciosas. Para clase, compara la recuperación con la respuesta y pregunta qué ocurre si se omite el fragmento adecuado.

## 6. Pruebas que conviene hacer antes de clase

1. Repite la ingesta de los TXT y comprueba que no aumenta el número de filas de una URI sin cambios.
2. Modifica una copia de un TXT, ingiérela y verifica que cambia `generation` y el contenido de su fila.
3. Prueba un PDF y verifica texto y páginas frente al original. PDFs escaneados, tablas complejas y límites de Document AI pueden afectar a la extracción.
4. Usa `--solo-buscar` para comparar una pregunta literal con una pregunta formulada de otra forma.
5. Prueba una pregunta sin respuesta y revisa las fuentes. La búsqueda vectorial siempre encuentra vecinos, por lo que la abstención del modelo no está garantizada.
6. Si un embedding falla o se trunca, revisa cuotas y permisos y repite la ingesta. Los errores aparecen en terminal y la versión anterior de la tabla se conserva.

El boceto usa búsqueda exacta sin índice vectorial; es apropiada para un corpus pequeño, pero puede ser más costosa y lenta al crecer. Tampoco implementa OCR adicional, borrados sincronizados, reintentos automáticos, control de acceso por documento, autenticación de usuarios, evaluación automática ni un filtro de relevancia. El troceado TXT por palabras no preserva necesariamente párrafos ni aporta solapamiento. Hay límites de tamaño de parámetros y documentos: comienza con archivos pequeños.

## 7. Limpieza

Conserva lo que necesites. `terraform destroy` no borra un bucket con objetos ni un dataset con tablas; el modelo y las tablas creados por los scripts no los administra Terraform. Para borrar el laboratorio, primero revisa en la consola exactamente los objetos, tablas y modelo a eliminar y elimina **solo** los de esta práctica; el procesador `bq-created-layout-parser` puede ser compartido con otros usos, compruébalo antes de tocarlo. Después:

```bash
cd infraestructura
terraform plan -destroy
terraform destroy
```

Confirma que el plan afecta únicamente a recursos de esta práctica. Las APIs habilitadas permanecen activas. No borres el proyecto completo si contiene recursos ajenos.

## Referencias

- [RAG con PDF en BigQuery](https://docs.cloud.google.com/bigquery/docs/rag-pipeline-pdf).
- [AI.CHUNK_DOCUMENT y requisitos](https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/bigqueryml-syntax-ai-chunk-document).
- [AI.GENERATE_EMBEDDING](https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/bigqueryml-syntax-ai-generate-embedding).
- [VECTOR_SEARCH](https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/search_functions).
- [OpenAI Responses API](https://developers.openai.com/api/docs/guides/text?lang=python).
