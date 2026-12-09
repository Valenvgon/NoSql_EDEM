# Práctica 3 — Buscar imágenes y textos con embeddings

## Objetivo

Vas a crear un buscador que compare una pregunta escrita con **imágenes y textos**. Usaremos el notebook para ver las imágenes, generar sus embeddings y ordenar los resultados mediante similitud coseno.

La práctica incluye tres imágenes de ejemplo —un gato, una playa y un pan— y tres frases. También puedes añadir tus propias imágenes y textos.

```text
Textos  ──→ un embedding por texto  ──┐
                                      ├──→ índice local
Imágenes ─→ un embedding por imagen ─┘          ↑
                                                  │ comparar por coseno
Pregunta escrita ─→ embedding de la pregunta ─────┘
                         ↓
         resultados: imágenes y textos ordenados
```

**Teoría:** un modelo multimodal puede representar imágenes y textos en un espacio vectorial compartido. Así podemos comparar vectores aunque el origen de uno sea una imagen y el del otro una pregunta. El embedding no es una respuesta redactada y la similitud no es una probabilidad de acierto.

## 1. Preparar Google Cloud

Necesitas un proyecto con facturación activa, la API de Vertex AI habilitada y permisos para usar modelos, por ejemplo `roles/aiplatform.user`. Puedes reutilizar el proyecto y las credenciales de las prácticas anteriores. Consulta al docente si es un proyecto compartido.

En una terminal, sustituyendo `ID_DE_TU_PROYECTO` por tu ID:

```bash
gcloud auth login
gcloud config set project ID_DE_TU_PROYECTO
gcloud services enable aiplatform.googleapis.com
gcloud auth application-default login
gcloud auth application-default set-quota-project ID_DE_TU_PROYECTO
```

Usaremos `gemini-embedding-2`. Para este modelo, el endpoint europeo es la **multirregión `eu`**, no la región `europe-west1` utilizada en la práctica 4. La práctica funciona de forma independiente y no crea ni utiliza tablas de BigQuery.

Las llamadas a Vertex AI pueden generar costes. Los textos y las imágenes se envían a Google Cloud; utiliza únicamente contenido autorizado para ello.

Utiliza frases cortas: Gemini Embedding 2 tiene un límite de entrada y puede truncar contenido largo. El programa rechaza las respuestas que informen de truncado, pero la ausencia de esa indicación no demuestra por sí sola que un texto muy largo se haya procesado completo.

## 2. Preparar el entorno

Desde la carpeta `NoSql_day2/practica_cuenta_propia/practica_3`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

En Windows PowerShell, activa el entorno con `.venv\Scripts\Activate.ps1`. Si todavía no tienes un `.env` en esta carpeta, créalo:

```bash
cp .env.example .env
```

Edita `.env`:

```dotenv
GOOGLE_CLOUD_PROJECT=ID_DE_TU_PROYECTO
EMBEDDING_LOCATION=eu
```

No copies encima de un `.env` que ya tengas. Las variables de la terminal tienen prioridad sobre `.env`. Se utiliza `EMBEDDING_LOCATION` para no confundir esta ubicación con `GOOGLE_CLOUD_LOCATION` de las prácticas anteriores. No necesitas descargar claves JSON.

## 3. Explorar el corpus

Abre el notebook:

```bash
jupyter lab practica_multimodal.ipynb
```

También puedes abrirlo en VS Code y elegir el intérprete de `.venv`. Ejecuta las celdas en orden. La primera muestra las tres frases de `datos/textos.json` y las imágenes de `datos/imagenes_ejemplo/`.

**Teoría:** cada frase y cada imagen es un elemento independiente del corpus. El programa envía solo los bytes de cada imagen: no utiliza el nombre del archivo como descripción para generar el vector.

## 4. Crear los embeddings

Ejecuta la celda **Generar los embeddings**. El programa:

1. Envía cada frase por separado al modelo.
2. Envía cada imagen por separado, sin añadir una descripción textual.
3. Recibe un vector de 768 dimensiones para cada elemento.
4. Guarda los resultados en un nuevo `resultados/indice_.../indice.json`.

Con los ejemplos incluidos se realizan **seis peticiones**. Volver a ejecutar esa celda crea un índice nuevo y repite las llamadas. Si una llamada falla antes del final no se crea un índice completo; corrige el error y vuelve a ejecutar, teniendo en cuenta las posibles llamadas ya realizadas.

El JSON es un índice local de la práctica, no una base de datos. Incluye los textos, los vectores, las rutas locales de las imágenes y sus huellas; `resultados/` se excluye de Git. Las rutas pueden no existir en otro ordenador.

**Teoría:** `gemini-embedding-2` coloca los vectores de texto e imagen en un espacio compartido. A diferencia de `gemini-embedding-001`, este modelo no usa el campo `task_type`: en los textos se indica el propósito mediante instrucciones en la propia entrada. Las imágenes se envían como imágenes independientes.

## 5. Hacer una pregunta

En la última celda cambia el valor de `pregunta` y ejecútala:

```python
pregunta = '¿Dónde aparece un gato descansando en casa?'
```

El programa hace **una petición** para obtener el vector de la pregunta y lo compara en local con todos los vectores guardados. La salida muestra el texto o la imagen, la similitud y la distancia coseno. Si el archivo de imagen ya no existe o ha cambiado, avisa: el vector corresponde a la imagen original.

Prueba también:

```text
¿Dónde hay olas del mar junto a la arena?
¿Qué contenido muestra pan recién hecho?
```

Para otra pregunta, cambia el texto y ejecuta de nuevo solo la última celda. No hace falta volver a generar los embeddings del corpus mientras no cambien sus datos. Los resultados pueden variar; comprueba si el texto o la imagen realmente tienen relación con la pregunta.

**Teoría:** la similitud coseno compara la dirección de los vectores; la distancia coseno es `1 - similitud`. Mayor similitud y menor distancia indican vectores más cercanos. El modelo puede equivocarse y siempre ordenará los elementos disponibles, incluso si ninguno responde a la pregunta.

## 6. Probar tus propias imágenes

1. Copia archivos PNG, JPEG o WebP a `datos/mis_imagenes/`.
2. Si quieres, cambia las frases en `datos/textos.json`, manteniendo una lista JSON de textos.
3. En la primera celda del notebook, cambia:

   ```python
   carpeta_imagenes = ROOT / 'datos/mis_imagenes'
   ```

4. Vuelve a ejecutar las celdas en orden para generar un índice nuevo y hacer preguntas.

La práctica limita cada archivo a 8 MB de forma local para el laboratorio y comprueba su formato; no es una afirmación del límite de la API. Si cambias o sustituyes una imagen después de indexarla, vuelve a generar su índice: el vector anterior describe la versión original.

## Alternativa: ejecutar desde la terminal

Puedes hacer el mismo proceso sin notebook. Primero crea el índice:

```bash
python indexar.py
```

Copia la ruta de `indice.json` que se imprime y utilízala para buscar:

```bash
python buscar.py --indice "RUTA_DEL_INDICE.json" --pregunta "¿Dónde hay una playa?"
```

La terminal muestra las rutas de las imágenes; el notebook, además, las visualiza. Para usar una carpeta propia:

```bash
python indexar.py --imagenes datos/mis_imagenes
```

## 7. Preguntas para clase

1. ¿Qué resultados aparecen para «un gato descansando»? ¿Hay imágenes y textos relacionados?
2. ¿Qué cambia al preguntar por la playa? ¿Y al preguntar por un tema ausente?
3. ¿Por qué no se debe comparar un vector de esta práctica con otro de `gemini-embedding-001`, aunque ambos tengan 768 dimensiones?
4. ¿Qué cambia respecto a la práctica 4, donde los fragmentos se guardan en BigQuery?

**Idea clave:** el modelo y la dimensión deben ser compatibles. Los embeddings de modelos distintos no se deben mezclar en una búsqueda. En esta práctica el corpus queda en un archivo local; BigQuery sería una posible ampliación, pero no se configura aquí.

## Si algo falla

- **Falta el proyecto o aparecen errores de autenticación:** revisa `.env` y ejecuta `gcloud auth application-default login`.
- **Ubicación no compatible:** utiliza `EMBEDDING_LOCATION=eu`; `europe-west1` no es el endpoint regional de este modelo.
- **Imagen inválida:** comprueba que sea PNG, JPEG o WebP y que pese menos de 8 MB para este laboratorio.
- **No se encuentra el índice:** usa la ruta completa que imprimió `indexar.py` y comprueba que la indexación terminó correctamente.
- **No aparece una imagen en el notebook:** comprueba que el archivo original siga en su ruta; si cambió, genera el índice de nuevo.
- **Error 403 o 429:** comprueba los permisos, la API y las cuotas con el administrador del proyecto.

## Referencias

- [Embeddings multimodales y formatos de entrada](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/embeddings/get-multimodal-embeddings).
- [Gemini Embedding 2 y su espacio multimodal](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/embedding-2).
- Las imágenes de `datos/imagenes_ejemplo/` son ejemplos generados para esta práctica.
