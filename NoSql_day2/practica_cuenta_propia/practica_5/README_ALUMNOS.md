# Práctica 5 — Pregunta a tus documentos

En esta práctica construirás un RAG: subirás documentos, generarás sus embeddings en BigQuery y harás preguntas desde Python. El programa buscará los fragmentos más relacionados y enviará su texto a OpenAI para redactar una respuesta con fuentes. Trabaja con los datos ficticios incluidos y sigue las indicaciones del profesor para las cuentas y el coste.

## 1. Entender el recorrido

Un **chunk** es un fragmento de un documento. Un **embedding** es una lista de números que representa su significado. Cuando escribes una pregunta, la convertimos con el mismo modelo en otra lista de números, y BigQuery busca los fragmentos más próximos. Después el modelo de OpenAI recibe esos fragmentos como contexto para contestar.

```text
Primera parte: documentos → Cloud Storage → chunks → embeddings en BigQuery
Segunda parte: pregunta → búsqueda de chunks → OpenAI → respuesta y fuentes
```

## 2. Preparar las herramientas

Necesitas Python 3.10+, Terraform, Google Cloud CLI, un proyecto de Google Cloud con facturación y una clave de la API de OpenAI. El profesor indicará qué proyecto usar y qué permisos están disponibles. Desde la raíz del repositorio:

```bash
cd NoSql_day2/practica_cuenta_propia/practica_5
gcloud auth login
gcloud auth application-default login
gcloud config set project TU_PROJECT_ID
gcloud auth application-default set-quota-project TU_PROJECT_ID
```

Cambia `TU_PROJECT_ID` por el identificador de tu proyecto en los dos comandos. Los dos inicios de sesión tienen propósitos distintos: uno para la CLI y otro para los programas que usan las bibliotecas de Google Cloud.

## 3. Crear la infraestructura

Entra en la carpeta y copia la configuración de ejemplo:

```bash
cd infraestructura
cp terraform.tfvars.example terraform.tfvars
```

Abre `terraform.tfvars` y cambia `project_id` y `bucket_name`. El nombre del bucket debe ser único globalmente; incluye tu identificador de proyecto y un sufijo propio. Mantén `location = "EU"` y los otros valores de ejemplo salvo que el profesor indique otra cosa.

Ejecuta estos comandos, uno a uno:

```bash
terraform init
terraform validate
terraform plan
terraform apply
terraform output
```

`init` prepara los proveedores; `validate` comprueba la configuración; `plan` muestra los cambios; `apply` los crea tras tu confirmación. `output` muestra los nombres que necesitas para la siguiente sección. Revisa el plan antes de aceptarlo. Estos recursos y su uso pueden generar costes.

Vuelve a la carpeta de la práctica:

```bash
cd ..
```

## 4. Preparar Python y las claves

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

En PowerShell, activa el entorno con `.venv\Scripts\Activate.ps1`. Edita `.env` con el proyecto, ubicación, bucket, dataset y conexión que has visto en `terraform output`. Añade tu clave en `OPENAI_API_KEY` y asegúrate de que `OPENAI_MODEL` es accesible para tu cuenta. Una suscripción a ChatGPT no es una clave de API. Guarda la clave solo en tu entorno, no en el código ni en Git.

## 5. Primera parte: ingestar documentos

Primero usa los documentos ficticios incluidos:

```bash
python scripts/ingestar.py datos/ejemplos/*.txt
```

El comodín `*.txt` incluye los horarios, el menú, los portfolios ficticios de los profesores y el plan de estudios. Si ya cargaste los seis documentos iniciales y solo necesitas añadir los nuevos, ejecuta `python scripts/ingestar.py datos/ejemplos/profesor*.txt datos/ejemplos/plan_estudios_master.txt`. Volver a ingerir los archivos ya cargados los sube de nuevo y regenera sus embeddings, con el coste correspondiente.

Estos comodines funcionan en Bash o Zsh. En PowerShell, para cargar todos los ejemplos usa:

```powershell
$archivos = Get-ChildItem datos/ejemplos/*.txt | ForEach-Object { $_.FullName }
python scripts/ingestar.py $archivos
```

El script sube cada original al bucket. BigQuery agrupa los TXT en fragmentos de 200 palabras y pide al modelo de Google un vector para cada uno. Después guarda el texto y sus vectores en `chunks_embeddings`. La salida de la terminal indica cuántos fragmentos se han indexado.

Abre BigQuery en la consola y consulta la tabla. Cambia `TU_PROJECT_ID` por tu proyecto y, si usaste otro dataset, cambia también su nombre:

```sql
SELECT uri, chunk_id, pagina_inicio, pagina_fin,
       ARRAY_LENGTH(embedding) AS dimensiones, content
FROM `TU_PROJECT_ID.practica_5_rag.chunks_embeddings`
ORDER BY uri, chunk_id;
```

Busca el texto de cada documento y comprueba que cada vector tiene 768 dimensiones. En los TXT no hay páginas, así que los campos de página aparecen vacíos.

Si el profesor lo indica, coloca un PDF pequeño y autorizado en `datos/documentos/` y ejecuta:

```bash
python scripts/ingestar.py "datos/documentos/tu_documento.pdf"
```

Sustituye el nombre por el de tu archivo. Para los PDF, BigQuery usa Document AI para extraer y dividir el contenido y registrar las páginas. Comprueba en la tabla que el texto y las páginas tienen sentido. Si el PDF es ilegible o el procesamiento falla, consulta al profesor.

## 6. Segunda parte: buscar fragmentos

```bash
python scripts/preguntar.py "¿Qué clases hay el viernes por la mañana?" --solo-buscar
```

El script genera el embedding de la pregunta y muestra los fragmentos más próximos, su origen y su distancia coseno. En esta fase no llama a OpenAI. Una distancia menor indica mayor similitud; no significa que la respuesta sea necesariamente correcta.

Localiza en la salida las asignaturas del viernes por la mañana. Abre `datos/ejemplos/viernes.txt` para contrastarlas con la fuente.

## 7. Generar la respuesta

```bash
python scripts/preguntar.py "¿Qué clases hay el viernes por la mañana?"
```

Ahora, después de mostrar los fragmentos, el programa los envía con la pregunta a OpenAI y muestra una respuesta con referencias como `[1]`. Comprueba que cada referencia corresponde a uno de los fragmentos recuperados.

Prueba otra pregunta y cambia el número de resultados:

```bash
python scripts/preguntar.py "¿Cuándo se imparte Terraform?" --top-k 2
python scripts/preguntar.py "¿Quién imparte Terraform el jueves y qué hay de primer plato ese día?"
python scripts/preguntar.py "¿Dónde ha trabajado Marta Sánchez y qué práctica de Terraform propone el plan de estudios?" --top-k 8
python scripts/preguntar.py "¿Cuál es la política de vacaciones?"
```

La pregunta sobre Terraform y el menú necesita información de `jueves.txt` y `menu_semanal.txt`: revisa que ambos documentos aparezcan entre los fragmentos. Para la pregunta sobre la trayectoria y la práctica, busca evidencias en el portfolio de Marta y el plan de estudios; aunque aumentes `--top-k`, recuperar ambos no está garantizado. La información sobre vacaciones no aparece en los ejemplos. Comprueba si el modelo reconoce que no tiene información. La búsqueda siempre intenta devolver vecinos aunque sean poco relevantes, así que hay que revisar tanto el contexto como la respuesta.

## 8. Actividades

1. Formula de otra manera la pregunta sobre el horario del viernes y observa si recuperas el mismo fragmento.
2. Compara `--solo-buscar` con la respuesta final. ¿Qué información aporta cada fase?
3. Añade un TXT ficticio propio en UTF-8 y realiza una pregunta cuya respuesta aparezca en él.
4. Cambia el contenido del TXT y vuelve a ingerirlo con el mismo nombre. Revisa el contenido y la columna `generation` en BigQuery. El nombre identifica al documento y reemplazarlo cambia la versión del objeto.
5. Explica por qué los embeddings de la pregunta y de los documentos deben usar el mismo modelo, aunque la respuesta final la redacte OpenAI.

Si aparece un error de permisos, revisa primero que `.env`, el proyecto y la ubicación coincidan con los outputs y consulta al profesor. Si se sube un documento pero falla la generación, la versión anterior de sus vectores se conserva: vuelve a ejecutar la ingesta tras corregir el problema.

Al terminar, sigue las instrucciones de limpieza del profesor. No borres recursos de otros compañeros ni proyectos compartidos.
