# Práctica 1 — Primeros embeddings con Gemini en Vertex AI

En esta práctica generarás embeddings con `gemini-embedding-001` y harás una búsqueda semántica mínima sobre tres textos de Google Cloud.

## El recorrido completo

```text
Documento original
    ├─ 01: observar una separación visual de palabras y signos
    └─ 02: elegir fragmentos o chunks (con posible solapamiento)
            └─ 03: enviar cada fragmento a Gemini → un vector por chunk
                    └─ 04: comparar vectores → similitud, distancia y ángulo
                            └─ ejercicio final: ordenar documentos para una consulta
```

Esta separación en palabras y signos es **didáctica**, no es el tokenizador real de Gemini. Un token real puede ser una palabra, parte de ella, espacios o signos, y no necesariamente coincide con nuestras unidades. El modelo tokeniza internamente cada texto que recibe; el chunking es una decisión previa de la aplicación y puede hacerse por palabras, caracteres, frases o tokens. Este laboratorio no puede mostrar cómo el modelo genera internamente cada coordenada del vector: sí muestra el texto enviado, el recuento de tokens que devuelva la API y el embedding real resultante.

El modelo de embeddings **no redacta respuestas**: convierte textos en vectores. La búsqueda final devuelve los documentos más cercanos según la consulta. Para generar una respuesta redactada habría que añadir otro modelo generativo, fuera de esta práctica.

## Antes de empezar: el modelo no se despliega

`gemini-embedding-001` es un modelo publicado y gestionado por Google en Vertex AI. No hace falta crear una máquina, un clúster ni un endpoint propio: habilitas la API y llamas al endpoint regional publicado por Google. Si más adelante llevamos este ejercicio a producción, se desplegaría **nuestra aplicación** —por ejemplo, en Cloud Run—, no el modelo.

Para este modelo usamos `us-central1`, la región documentada para el endpoint de Vertex AI. No la cambies sin comprobar la disponibilidad del modelo y los requisitos de residencia de datos de tu proyecto.

## Qué aprenderás

1. Generar un vector de 3.072 dimensiones para cada texto.
2. Usar `RETRIEVAL_DOCUMENT` al indexar un texto y `RETRIEVAL_QUERY` al representar una búsqueda.
3. Calcular similitud coseno y ordenar documentos por relevancia.
4. Entender que el siguiente paso sería guardar los vectores en una base de datos vectorial.

Los tres embeddings de los documentos se mantienen en memoria para que el ejemplo sea muy pequeño y visible. No se crea ninguna base de datos ni recurso persistente.

## Requisitos en Google Cloud

Trabaja con un proyecto de prácticas y facturación activa. La identidad que ejecute el programa necesita el permiso `aiplatform.endpoints.predict`; el rol predefinido habitual es **Vertex AI User** (`roles/aiplatform.user`). Para habilitar la API necesitas además `serviceusage.services.enable`, que suele concederse con **Service Usage Admin**.

Si no tienes esos permisos, pídelos al administrador del proyecto antes de continuar.

## Preparación

Abre una terminal en `NoSql_day2/practica_cuenta_propia/practica_1` y sustituye `ID_DE_TU_PROYECTO` por el identificador real del proyecto:

```bash
gcloud config set project ID_DE_TU_PROYECTO
gcloud services enable aiplatform.googleapis.com
gcloud auth application-default login
gcloud auth application-default set-quota-project ID_DE_TU_PROYECTO

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export GOOGLE_CLOUD_PROJECT=ID_DE_TU_PROYECTO
export GOOGLE_CLOUD_LOCATION=us-central1
```

`gcloud auth application-default login` crea credenciales de desarrollo locales. No descargues una clave JSON de una cuenta de servicio ni la subas al repositorio.

Como alternativa a los dos `export`, si todavía no tienes `.env`, copia `.env.example` a `.env` y sustituye el ID:

```bash
cp .env.example .env
```

El programa carga `.env` automáticamente desde la carpeta de la práctica. Si una variable ya existe en tu terminal, conserva ese valor: puedes usar `unset GOOGLE_CLOUD_PROJECT` o `unset GOOGLE_CLOUD_LOCATION` para volver a usar el de `.env`. No copies encima de un `.env` que ya hayas configurado. El archivo `.env` está excluido de Git. El proyecto en `.env` no sustituye la autenticación ADC del paso anterior.

## Paso 1 — Observar una separación en unidades

```bash
python 01_tokens.py
python 01_tokens.py --texto 'El gato duerme en el sofá.'
```

Se muestran las palabras y los signos con sus posiciones en el texto. Es una representación visual local: **no son los tokens reales del modelo ni sus identificadores**. Por ejemplo, Gemini podría separar `sofá` o un espacio de otra forma. Este paso no realiza peticiones a Google Cloud.

## Paso 2 — Crear chunks

```bash
python 02_chunks.py
python 02_chunks.py --tamano 6 --solapamiento 2
```

El programa agrupa las unidades visuales del paso anterior en fragmentos y muestra cuáles se repiten entre fragmentos consecutivos. El solapamiento conserva algo de contexto en los límites, a cambio de repetir texto. Aquí los tamaños se expresan en unidades visuales, **no en tokens de Gemini**. No realiza peticiones a Google Cloud.

Prueba a cambiar el tamaño y el solapamiento: ¿qué información pierde un chunk cuando es demasiado pequeño? ¿Qué texto aparece repetido?

## Paso 3 — Generar un embedding real por chunk

```bash
python 03_embeddings.py
```

Para cada chunk, el script enseña el texto enviado, el número de dimensiones y las diez primeras coordenadas del vector. También muestra el recuento de tokens y si hubo truncado cuando Vertex AI devuelve esas estadísticas. Este recuento sí corresponde a la respuesta de Vertex AI, pero no revela los límites ni los identificadores de cada token.

Con `--ver` puedes elegir qué parte observar:

```bash
python 03_embeddings.py --ver tokens
python 03_embeddings.py --ver chunks
python 03_embeddings.py --ver embeddings
python 03_embeddings.py --ver todo
```

`tokens` muestra las unidades visuales didácticas, no los tokens reales de Gemini. `chunks` muestra los fragmentos. Estas dos opciones trabajan en local, sin peticiones ni JSON de respuesta. `embeddings` (la opción por defecto) llama al modelo y muestra sus vectores; `todo` muestra las unidades, los chunks y los embeddings. Ambas hacen una petición por chunk y pueden generar costes.

En cada ejecución de `embeddings` o `todo`, el programa guarda automáticamente la **respuesta JSON completa y original** de Vertex AI en `resultados_embeddings/ejecucion_.../chunk_001.json`, `chunk_002.json`, etc. La consola indica la ruta de cada fichero y el texto de su chunk. Se crea una carpeta nueva por ejecución para no sobrescribir resultados anteriores, incluso si una petición posterior falla. Puedes abrir los archivos en tu editor; el vector está dentro de `predictions[0].embeddings.values`. La carpeta predeterminada está excluida de Git.

Puedes elegir otra carpeta base para tus resultados:

```bash
python 03_embeddings.py --ver todo --salida ./mis_resultados
```

Una carpeta personalizada no queda excluida automáticamente de Git. Puedes combinar las opciones con tu propio texto y el tamaño de los chunks:

```bash
python 03_embeddings.py --ver todo --texto 'El gato duerme en el sofá.' --tamano 4 --solapamiento 1
```

Para ver todas las coordenadas de cada vector:

```bash
python 03_embeddings.py --completo
```

El embedding de 3.072 números representa el chunk completo. El modelo utiliza internamente una red neuronal entrenada para producir el vector; no podemos reconstruir su cálculo interno ni interpretar cada número como una palabra concreta.

## Paso 4 — Comparar vectores

```bash
python 04_similitud.py
python 04_similitud.py --chunks
```

El primer comando compara tres frases completas; el segundo compara los chunks del texto de ejemplo. Ambos usan `SEMANTIC_SIMILARITY` para comparar pares simétricos. Cada texto se envía una vez al modelo y las comparaciones posteriores se calculan localmente.

Para cada pareja se muestra el producto escalar, las normas, la similitud coseno, la distancia coseno (`1 - similitud`) y el ángulo (`arccos(similitud)`). Dos vectores con el mismo sentido tienen similitud 1, distancia 0 y ángulo 0°. La similitud **no es un porcentaje de certeza**, y los valores concretos dependen del modelo, los textos y el tipo de tarea.

Para el primer comando espera que las dos frases sobre el gato estén normalmente más próximas entre sí que la frase sobre Marte; compruébalo con los valores obtenidos. Las comparaciones entre chunks del segundo comando también pueden verse influidas por el solapamiento.

## Paso 5 — Reunirlo todo: búsqueda semántica

```bash
python embed_and_search.py
```

La salida tendrá esta forma; los valores numéricos y el orden exacto pueden variar:

```text
Consulta: ¿Qué servicio de Google Cloud usaría para guardar imágenes y archivos?

Modelo: gemini-embedding-001 | dimensiones: 3072

Resultados ordenados por similitud coseno:
- 0.xxxx  Cloud Storage: Cloud Storage conserva archivos, imágenes, vídeos y otros objetos.
- 0.xxxx  Firestore: Cloud Firestore guarda datos de aplicación en colecciones y documentos JSON.
- 0.xxxx  Bigtable: Cloud Bigtable almacena grandes volúmenes de datos de baja latencia en tablas de columnas anchas.
```

Puedes probar otra consulta:

```bash
python embed_and_search.py --query '¿Dónde guardo documentos JSON de una aplicación?'
```

El script realiza cuatro predicciones por ejecución: una por cada documento y una para la consulta.

## Qué está ocurriendo

| Elemento | Tipo de tarea | Motivo |
| --- | --- | --- |
| Tres textos del corpus | `RETRIEVAL_DOCUMENT` | Son los documentos que queremos recuperar. |
| Pregunta del usuario | `RETRIEVAL_QUERY` | Es la búsqueda contra ese corpus. |

El modelo convierte cada texto en una lista de 3.072 números. La similitud coseno compara la dirección de esas listas: cuanto mayor es el resultado, más próximo es el significado de los textos según el modelo.

No uses `SEMANTIC_SIMILARITY` para una búsqueda de documentos: es apropiado para comparar dos textos simétricos, no para la relación consulta-documento.

## Errores comunes

- **`403 Permission ... aiplatform.endpoints.predict`**: solicita el rol `roles/aiplatform.user` para tu usuario o para la cuenta de servicio de la aplicación.
- **`404` o modelo no encontrado**: confirma `GOOGLE_CLOUD_LOCATION=us-central1` y que `aiplatform.googleapis.com` está habilitada en el mismo proyecto.
- **`DefaultCredentialsError`**: repite `gcloud auth application-default login` y verifica que `GOOGLE_CLOUD_PROJECT` es el ID del proyecto, no su nombre visible.
- **Texto demasiado largo**: el ejercicio desactiva el truncado silencioso (`autoTruncate: false`) para que el error sea visible. En un caso real, divide el documento en fragmentos antes de crear los embeddings.

## Siguiente paso sugerido

Modifica `DOCUMENTS` en `embed_and_search.py` para añadir textos de la asignatura. Después, en la práctica siguiente podremos almacenar texto, vector y metadatos en una base de datos vectorial en vez de mantenerlos únicamente en memoria.

## Referencias oficiales

- [Generar embeddings de texto en Vertex AI](https://cloud.google.com/vertex-ai/generative-ai/docs/embeddings/get-text-embeddings)
- [Elegir el tipo de tarea para embeddings](https://cloud.google.com/vertex-ai/generative-ai/docs/embeddings/task-types)
- [Roles y permisos de Vertex AI](https://cloud.google.com/iam/docs/roles-permissions/aiplatform)
