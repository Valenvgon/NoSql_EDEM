# Recorrido con API key

Usaremos la clave facilitada para llamar a Gemini Developer API desde Python. Cada práctica tiene sus dependencias y su propio `.env`:

1. [Tokens, chunks y embeddings](practica_1/README.md).
2. [Matriz de similitud](practica_2/README.md).
3. [Búsqueda de imágenes y texto](practica_3/README.md).

No subas la clave a GitHub ni la escribas en el notebook. Si se filtra, avisa al docente para que la revoque y la sustituya. Las peticiones consumen la cuota del proyecto asociado a la clave y pueden generar costes. La clave no concede por sí misma acceso a BigQuery.

La clave debe poder utilizarse con **Gemini Developer API** y los modelos de las prácticas; una clave restringida exclusivamente a Vertex AI puede no servir para este recorrido. El docente puede comprobar o gestionar las claves del proyecto en [Google AI Studio](https://aistudio.google.com/apikey).

Se utiliza Gemini Developer API, que no permite seleccionar aquí la región `europe-west1` de Vertex AI. En las prácticas 1 y 2 se usa `gemini-embedding-001` y en la 3 `gemini-embedding-2`; no mezcles sus vectores. La disponibilidad de modelos, cuotas y tratamiento de datos depende de la cuenta y de las condiciones de Google. Consulta [claves de Gemini](https://ai.google.dev/gemini-api/docs/api-key), [embeddings](https://ai.google.dev/gemini-api/docs/embeddings) y [precios](https://ai.google.dev/gemini-api/docs/pricing).
