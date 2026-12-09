# Práctica 2 — Matriz de similitud semántica

En esta práctica compararás palabras o frases con embeddings reales de `gemini-embedding-001`. Un notebook calcula con NumPy la similitud coseno de todos los pares y genera un mapa de calor interactivo en HTML.

```text
Palabras o frases → Gemini Embedding → vectores → matriz coseno → HTML interactivo
```

Se utiliza `SEMANTIC_SIMILARITY` para todos los textos, porque aquí se comparan dos textos de forma simétrica. Para buscar documentos a partir de una consulta, utiliza los tipos `RETRIEVAL_QUERY` y `RETRIEVAL_DOCUMENT` de la práctica 1. El modelo no genera respuestas redactadas.

## Requisitos

Necesitas Python 3.10 o superior, Google Cloud CLI y un proyecto de Google Cloud con facturación activa, Vertex AI API habilitada y permiso para llamar al modelo. El rol `roles/aiplatform.user` es una opción habitual. El modelo se usa como servicio gestionado, sin crear un endpoint propio. Este ejemplo utiliza `us-central1`.

Si ya hiciste la práctica 1, puedes reutilizar el mismo proyecto y tus credenciales locales. Si no, selecciona tu proyecto y autentícate:

```bash
gcloud auth login
gcloud config set project ID_DE_TU_PROYECTO
gcloud services enable aiplatform.googleapis.com
gcloud auth application-default login
gcloud auth application-default set-quota-project ID_DE_TU_PROYECTO
```

Sustituye `ID_DE_TU_PROYECTO` por el ID real. Si no puedes habilitar la API o asignar el proyecto de cuota, consulta al administrador del proyecto.

## Preparación

Desde `NoSql_day2/practica_cuenta_propia/practica_2`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

En Windows PowerShell, activa el entorno con `.venv\Scripts\Activate.ps1`. Si todavía no tienes un `.env` en esta carpeta, crea uno a partir del ejemplo:

```bash
cp .env.example .env
```

Edita `.env` y escribe tu ID de proyecto. El archivo de la práctica 1 es independiente: utiliza una configuración propia en esta carpeta o define las variables en tu terminal. Si ya tenías un `.env`, consérvalo y no ejecutes `cp` encima. El programa usa las credenciales ADC de `gcloud`; no hace falta una clave JSON. Las variables ya exportadas en la terminal tienen prioridad sobre `.env`.

## Abrir el notebook

Con el entorno activo:

```bash
jupyter lab semantic_similarity.ipynb
```

También puedes abrir [semantic_similarity.ipynb](semantic_similarity.ipynb) en VS Code y seleccionar el intérprete de `.venv`. En ambos casos ejecuta las celdas en orden.

1. La primera celda de código usa por defecto `textos = frases`: tres ejemplos de océano, tres de espacio y tres de cocina. Puedes seleccionar `textos = palabras` o escribir tu propia lista.
2. Ejecuta la celda de generación. **Cada texto realiza una petición** a Vertex AI; volver a ejecutar esa celda crea nuevas peticiones y puede generar costes.
3. Calcula la matriz y explora el gráfico. Al pasar por una celda verás los textos completos y su similitud.
4. Abre `matriz_similitud.html` desde la carpeta que indique el notebook. Es interactivo y se puede abrir sin conexión una vez generado.

Cada ejecución crea una carpeta distinta en `resultados/`, excluida de Git. Contiene `textos.json` con el orden de los textos y una respuesta original `respuesta_001.json`, etc., por cada petición completada. Al ejecutar la celda del gráfico también se crean `matriz_similitud.html` y `matriz_similitud.csv`. Los índices del CSV siguen el orden de `textos.json`. Si falla una petición, las respuestas anteriores quedan guardadas, pero no se calcula una matriz parcial automáticamente.

El HTML incluye los textos de la práctica y sus puntuaciones, y los JSON contienen embeddings y respuestas del servicio. Comparte estos archivos solo si los textos son apropiados para ello. El `.env` y las credenciales no se deben compartir.

## Cómo interpretar la matriz

- Cada fila y columna representa un texto; la celda contiene su similitud coseno.
- La diagonal compara cada texto consigo mismo y debe valer aproximadamente 1.
- La matriz es simétrica: comparar A con B da lo mismo que comparar B con A.
- El coseno está entre -1 y 1. Mayor similitud indica vectores más próximos en dirección; no es una probabilidad ni un porcentaje de certeza.
- La distancia coseno es `1 - similitud` y el ángulo es `arccos(similitud)`. El notebook permite explorar una pareja concreta.

Para apreciar mejor las familias semánticas, el mapa utiliza por defecto una **escala relativa de color**. El mínimo y el máximo se calculan entre textos diferentes, sin incluir la diagonal, y se indican en la barra del gráfico. Las puntuaciones numéricas son las originales; solo cambia el color. Como cada matriz puede usar un rango distinto, la escala relativa puede hacer que diferencias pequeñas parezcan grandes. Para comparar colores entre ejecuciones, cambia la llamada a `mostrar_matriz(textos, similitudes, escala="fija")`: el rango será siempre de -1 a 1. Si no existen al menos dos valores diferentes fuera de la diagonal, se usa automáticamente la escala fija.

Las frases están agrupadas para que puedas buscar bloques en la diagonal, pero no se garantiza que el modelo ordene todos los ejemplos como esperamos. Los resultados guardados en el notebook de ejecuciones anteriores permanecen visibles hasta que vuelvas a ejecutarlo en orden.

Las puntuaciones se calculan al ejecutar el notebook; no son las cifras ilustrativas de una captura. Cambia los textos y compara palabras cercanas, frases equivalentes y temas distintos. Una relación intuitiva puede no aparecer siempre como esperas.

## Errores habituales

- **Falta `GOOGLE_CLOUD_PROJECT`:** revisa `practica_2/.env`, el ID real del proyecto y las variables de la terminal. Reinicia el kernel después de corregir la configuración si es necesario.
- **Error de credenciales:** ejecuta `gcloud auth application-default login` con la cuenta autorizada.
- **Error 403:** comprueba facturación, API, proyecto de cuota y permisos de `aiplatform.endpoints.predict`.
- **Error 404:** comprueba la región `us-central1` y el ID del proyecto.
- **Falta un paquete en el notebook:** selecciona el kernel de `.venv` e instala las dependencias en ese mismo entorno.
- **`mostrar_matriz() got an unexpected keyword argument 'escala'`:** el kernel tiene una versión anterior de la función en memoria. Recarga `semantic_utils` y vuelve a ejecutar la celda del gráfico; las variables `textos`, `similitudes` y `carpeta` ya calculadas se mantienen y no se llama de nuevo al modelo:

  ```python
  import importlib
  import semantic_utils
  importlib.reload(semantic_utils)
  ```

Referencias: [tipos de tarea para embeddings](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/embeddings/task-types), [API de embeddings](https://docs.cloud.google.com/gemini-enterprise-agent-platform/reference/models/text-embeddings-api) y [exportación HTML de Plotly](https://plotly.com/python/interactive-html-export/).
