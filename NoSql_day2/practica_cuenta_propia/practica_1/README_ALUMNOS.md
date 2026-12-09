# Práctica 1: de un texto a una búsqueda semántica

## El reto

Vamos a construir, paso a paso, un pequeño buscador capaz de encontrar textos relacionados con una pregunta por su significado. Para ello utilizaremos el modelo `gemini-embedding-001` de Google Cloud y programaremos nosotros mismos la preparación de los textos y la comparación de sus vectores.

Al terminar, tu programa recibirá una consulta como «¿Dónde puedo guardar fotografías?» y ordenará varios textos sobre servicios de Google Cloud según su similitud con la consulta.

No vas a entrenar un modelo. El modelo ya está disponible en Vertex AI: tu aplicación le enviará textos y recibirá vectores numéricos llamados **embeddings**. El modelo de embeddings no redacta una respuesta; devuelve números que utilizaremos para buscar documentos relacionados.

## Qué vas a aprender

Al terminar deberías ser capaz de:

1. Explicar qué es un token y distinguirlo de una palabra.
2. Dividir un texto en fragmentos o *chunks* y entender el solapamiento.
3. Generar e inspeccionar el embedding de un fragmento.
4. Calcular similitud coseno, distancia coseno y ángulo entre vectores.
5. Utilizar embeddings para ordenar documentos relevantes ante una consulta.

El recorrido será:

```text
Texto → unidades visuales → chunks → embeddings → comparación → búsqueda
```

> **Una precisión importante:** en esta práctica crearemos una división visual en palabras y signos para entender el proceso. Esa división **no son los tokens reales de Gemini**. En una aplicación, el chunking puede hacerse de distintas formas; el modelo tokeniza internamente cada fragmento que recibe. Vertex AI puede devolver el número de tokens utilizados, pero esta práctica no muestra sus identificadores ni sus límites reales.

## Preparación

Necesitas Python 3, Google Cloud CLI (`gcloud`) y un proyecto de Google Cloud con facturación activa y Vertex AI habilitado. Si trabajas con un proyecto de clase, pide al docente el ID y comprueba que tu cuenta dispone del permiso para llamar a Vertex AI, por ejemplo mediante el rol `roles/aiplatform.user`.

En la consola de Google Cloud, selecciona tu proyecto y habilita [Vertex AI API](https://console.cloud.google.com/apis/library/aiplatform.googleapis.com). No tienes que desplegar `gemini-embedding-001` ni crear una máquina: utilizaremos el modelo gestionado por Google en `us-central1`.

Abre una terminal y, sustituyendo `ID_DE_TU_PROYECTO` por el ID real, configura tu proyecto y las credenciales de aplicación:

```bash
gcloud auth login
gcloud config set project ID_DE_TU_PROYECTO
gcloud auth application-default login
gcloud auth application-default set-quota-project ID_DE_TU_PROYECTO
```

Si no puedes habilitar la API o asignar el proyecto de cuota, consulta al docente: estas operaciones requieren permisos en el proyecto. Las llamadas al modelo pueden generar costes. Usa textos breves y evita repetir peticiones innecesarias.

Crea una carpeta de trabajo propia y prepara el entorno:

```bash
mkdir mi_practica_embeddings
cd mi_practica_embeddings
python3 -m venv .venv
source .venv/bin/activate
pip install google-auth requests python-dotenv
```

Los comandos de activación de este documento son para macOS y Linux. En PowerShell utiliza `.venv\Scripts\Activate.ps1`.

Crea en esa carpeta un archivo `.env` con el ID de tu proyecto:

```dotenv
GOOGLE_CLOUD_PROJECT=ID_DE_TU_PROYECTO
GOOGLE_CLOUD_LOCATION=us-central1
```

> `os.getenv()` lee variables del entorno, pero **no abre `.env` por sí solo**. Puedes cargarlo con `python-dotenv`. Si una variable ya existe en la terminal, por defecto `load_dotenv` conserva ese valor. El ID de proyecto no sustituye a las credenciales creadas con `gcloud auth application-default login`.

No incluyas `.env`, claves de servicio ni credenciales en tu entrega. No necesitas descargar ninguna clave JSON.

## Archivos que vas a crear

| Archivo | Objetivo |
| --- | --- |
| `01_tokens.py` | Mostrar una división visual del texto. |
| `02_chunks.py` | Dividir el texto en fragmentos con solapamiento. |
| `03_embeddings.py` | Solicitar embeddings y guardar las respuestas originales. |
| `04_similitud.py` | Comparar vectores y explicar sus medidas. |
| `embed_and_search.py` | Unir todo en una búsqueda semántica. |

Puedes crear módulos auxiliares si quieres reutilizar funciones. Los nombres de funciones y la presentación son decisiones tuyas.

## Paso 1. Mirar el texto por dentro

**Construye** `01_tokens.py`. Parte de una frase, por ejemplo:

```text
El gato duerme en el sofá.
```

Haz que el programa muestre la frase original y una lista numerada con sus palabras y signos. Si quieres, añade sus posiciones dentro del texto y un argumento `--texto` para probar otras frases.

**Pistas:**

- `str.split()` puede ser un primer experimento; ¿qué ocurre con el punto final?
- El módulo `re` permite separar palabras y signos de puntuación.
- Identifica claramente la salida como **unidades visuales**, no como tokens reales de Gemini.

**Comprueba:** prueba con signos, tildes y varias frases. ¿Coincidirá siempre esta división con los tokens del modelo? ¿Por qué?

Este paso es local: no necesita llamar a Google Cloud.

## Paso 2. Crear chunks

**Construye** `02_chunks.py`. Recibe un texto, divídelo en unidades visuales y agrúpalas en fragmentos. Permite indicar el tamaño y el solapamiento entre fragmentos.

Por ejemplo, con las unidades `uno dos tres cuatro cinco`, tamaño 3 y solapamiento 1, los dos primeros fragmentos serían:

```text
Chunk 1: uno dos tres
Chunk 2: tres cuatro cinco
```

**Pistas:**

- Calcula el avance como `tamaño - solapamiento`.
- Comprueba que el tamaño sea mayor que cero y que el solapamiento sea mayor o igual que cero y menor que el tamaño.
- `argparse` puede ayudarte a ofrecer `--texto`, `--tamano` y `--solapamiento`.
- Indica en pantalla qué unidades corresponden a cada chunk. Conserva el texto y su puntuación para el paso siguiente.

**Comprueba:** prueba con solapamiento cero y con un texto que no complete el último chunk. ¿Qué ocurre si el tamaño es pequeño? ¿Qué ventaja y qué coste tiene repetir parte del texto?

Este paso también es local. El tamaño se mide en unidades visuales, no en tokens reales del modelo.

## Paso 3. Generar embeddings

**Construye** `03_embeddings.py`. Debe tomar los chunks del paso anterior y generar un embedding para cada uno con `gemini-embedding-001` en Vertex AI.

El programa debe permitir elegir qué ver:

```bash
python 03_embeddings.py --ver tokens
python 03_embeddings.py --ver chunks
python 03_embeddings.py --ver embeddings
python 03_embeddings.py --ver todo
```

Las dos primeras vistas deben trabajar en local; las otras dos necesitan llamar al modelo. En pantalla, muestra el texto enviado, el número de dimensiones y unas pocas coordenadas del vector. Añade `--completo` para ver el vector entero. Si la respuesta incluye estadísticas, muestra el número de tokens y si el texto se truncó.

**Guarda también la respuesta JSON completa de Vertex AI**, una por chunk. Crea una carpeta diferente para cada ejecución, muestra la ruta en pantalla y evita sobrescribir los resultados anteriores. Así podrás abrir el JSON y examinar su estructura completa.

**Pistas para la llamada:**

- Carga `.env` antes de leer el proyecto y la región. Puedes usar `load_dotenv` y `os.getenv`.
- Para autenticarte, investiga `google.auth.default` y `AuthorizedSession` de `google.auth.transport.requests`.
- El endpoint regional tiene esta estructura:

  ```text
  https://us-central1-aiplatform.googleapis.com/v1/projects/ID_DEL_PROYECTO/locations/us-central1/publishers/google/models/gemini-embedding-001:predict
  ```

- Para cada texto, envía una petición `POST` con una única entrada. Esta es la forma del cuerpo que puedes completar con tu chunk:

  ```json
  {
    "instances": [{"content": "TU_CHUNK", "task_type": "RETRIEVAL_DOCUMENT"}],
    "parameters": {"autoTruncate": false, "outputDimensionality": 3072}
  }
  ```

- La lista de números está en `predictions[0].embeddings.values`. Las estadísticas, cuando estén disponibles, se encuentran en `predictions[0].embeddings.statistics`.
- El objeto respuesta de `requests` permite consultar el JSON y también los bytes originales. Guarda la respuesta completa, no solo el vector.
- `tempfile` y `pathlib` pueden ayudarte a crear carpetas únicas y guardar archivos.

**Comprueba:** ¿cuántas dimensiones devuelve cada chunk? Abre un JSON y localiza su vector. ¿Coincide el número de unidades visuales con el recuento de tokens devuelto por Vertex AI? Si no aparecen estadísticas, indícalo en lugar de inventar el dato.

El vector representa el fragmento completo. El servicio no muestra cómo se calcula cada coordenada dentro de la red neuronal; tampoco es correcto interpretar cada coordenada como una palabra concreta.

## Paso 4. Comparar frases o chunks

**Construye** `04_similitud.py`. Genera embeddings para estas tres frases y compara cada pareja:

```text
Un gato duerme en el sofá.
Un felino descansa sobre el sofá.
Una nave espacial viaja a Marte.
```

Utiliza `SEMANTIC_SIMILARITY` para generar los vectores, porque en este paso comparamos textos entre sí. Muestra el producto escalar, las normas, la similitud coseno, la distancia coseno y el ángulo en grados. Como ampliación, permite comparar también los chunks del paso 2.

**Pistas matemáticas:**

```text
producto escalar = suma(a[i] × b[i])
norma(a)         = raíz(suma(a[i]²))
similitud coseno = producto escalar / (norma(a) × norma(b))
distancia coseno = 1 - similitud coseno
ángulo           = arccos(similitud coseno), convertido a grados
```

`zip`, `sum` y `math` son suficientes para realizar el cálculo. Comprueba que ambos vectores tienen la misma dimensión y que ninguno tiene norma cero. Por el redondeo numérico, limita el valor que pasas a `acos` al intervalo `[-1, 1]`.

**Comprueba primero con vectores conocidos:** `[1, 0]` frente a `[1, 0]` debe dar similitud 1 y ángulo 0°; frente a `[0, 1]`, similitud 0 y ángulo 90°. Después observa las frases: ¿quedan las del gato más próximas entre sí? Los resultados pueden variar; la puntuación no es un porcentaje de certeza.

## Paso 5. Construir el buscador

**Construye** `embed_and_search.py`. Crea al menos tres textos cortos sobre Cloud Storage, Firestore y Bigtable. Después:

1. Genera un embedding para cada documento.
2. Acepta una pregunta predefinida y permite cambiarla, por ejemplo con `--query`.
3. Genera un embedding para la pregunta.
4. Calcula la similitud entre la pregunta y cada documento.
5. Ordena e imprime los documentos de mayor a menor similitud.

**Pistas:**

- Para búsqueda usa `RETRIEVAL_DOCUMENT` al procesar documentos y `RETRIEVAL_QUERY` para la consulta.
- Puedes mantener los vectores en memoria: todavía no necesitas una base de datos vectorial.
- Genera el vector de cada documento una vez por ejecución y reutilízalo para las comparaciones de esa ejecución.
- Empieza con «¿Dónde puedo guardar fotografías y archivos?» y prueba después una consulta sobre documentos JSON.

**Comprueba:** ¿qué documento aparece primero para cada consulta? Cambia las palabras de la pregunta manteniendo la intención. ¿El resultado sigue siendo razonable? No hay garantía de que un modelo ordene siempre todos los ejemplos exactamente como esperamos.

## Entrega

Entrega tus scripts, cualquier módulo auxiliar y un breve documento con:

- Una explicación de la diferencia entre unidad visual, token, chunk y embedding.
- Un ejemplo de chunks con tamaño y solapamiento indicados.
- La salida de una comparación de frases y tu interpretación de la similitud, la distancia y el ángulo.
- Dos consultas al buscador, sus resultados y una reflexión sobre si son razonables.
- Una respuesta JSON de ejemplo, si el docente la solicita y su contenido es adecuado para compartir.

No entregues `.env`, credenciales ni claves. Usa textos ficticios o autorizados; recuerda que los textos del paso 3 se envían a Google Cloud.

## Si te bloqueas

- **No se encuentra `GOOGLE_CLOUD_PROJECT`:** revisa el nombre en `.env`, carga el archivo antes de llamar a `os.getenv` y comprueba si otra variable en la terminal tiene prioridad.
- **Error de credenciales:** ejecuta `gcloud auth application-default login`. Iniciar sesión en `gcloud` y configurar las credenciales de aplicación son pasos diferentes.
- **Error 403:** comprueba el proyecto, la API, la facturación y el permiso `aiplatform.endpoints.predict` con el docente.
- **Error 404:** revisa el ID del proyecto, el modelo y la región `us-central1` en la URL.
- **Error por longitud:** divide el texto en chunks más pequeños. Con `autoTruncate: false`, la petición falla si el texto supera el límite en vez de recortarse silenciosamente.

## Documentación de apoyo

- [Generar embeddings de texto y formato de la respuesta](https://docs.cloud.google.com/gemini-enterprise-agent-platform/reference/models/text-embeddings-api).
- [Tipos de tarea para embeddings](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/embeddings/task-types).
- [Configurar credenciales de aplicación](https://cloud.google.com/docs/authentication/provide-credentials-adc).
