# Guía para desarrollar la práctica 1

Tu objetivo es construir una pequeña búsqueda semántica y entender cada paso. Puedes consultar los scripts de esta carpeta como referencia después de intentarlo. Sigue primero la preparación del [README](README.md).

## 1. Divide una frase

Escribe un script que reciba una frase y muestre por separado sus palabras y signos. Prueba con `Cloud Storage guarda imágenes y archivos.`

**Pista:** `re.finditer` puede ayudarte a encontrar palabras, signos y sus posiciones. Llama a lo que muestras «unidades visuales»: Gemini realiza su propia tokenización interna.

## 2. Construye chunks

Agrupa las unidades en fragmentos de tamaño configurable. Permite que fragmentos consecutivos compartan algunas unidades: es el solapamiento. Imprime el texto de cada fragmento y sus posiciones.

**Pista:** el avance puede ser `tamaño - solapamiento`. Comprueba que el tamaño sea positivo y el solapamiento menor que el tamaño.

## 3. Pide embeddings

Carga `GEMINI_API_KEY` desde `.env` con `python-dotenv`. Envía cada chunk a `gemini-embedding-001` usando Gemini Developer API y guarda la respuesta JSON original en un archivo diferente.

**Pistas:** la API recibe el texto en `content.parts`; utiliza el tipo de tarea `RETRIEVAL_DOCUMENT`. La respuesta contiene el vector en `embedding.values`. Guarda cada ejecución en una carpeta nueva. Para ver ejemplos de la petición, consulta [la documentación de embeddings](https://ai.google.dev/api/embeddings).

Añade un argumento para elegir `tokens`, `chunks`, `embeddings` o `todo`. Las dos primeras opciones deben funcionar localmente sin llamar a la API. Comprueba cuántas dimensiones devuelve cada vector y abre el JSON completo.

## 4. Compara los vectores

Genera vectores para varias frases y calcula la similitud coseno entre cada pareja. Muestra también la distancia `1 - coseno` y el ángulo en grados.

**Pista:** divide el producto escalar entre el producto de las normas. Para frases comparadas en igualdad de condiciones utiliza `SEMANTIC_SIMILARITY`. Un ángulo menor indica direcciones más cercanas.

## 5. Haz una búsqueda sencilla

Prepara tres documentos y una pregunta. Genera los embeddings de los documentos con `RETRIEVAL_DOCUMENT` y el de la pregunta con `RETRIEVAL_QUERY`; compara y ordena las puntuaciones de mayor a menor.

**Comprueba:** ¿el documento mejor clasificado tiene relación con la pregunta? Cambia la pregunta y explica cómo cambia el resultado. Una mayor similitud es una pista de relación semántica, no una garantía de que el contenido responda correctamente.
