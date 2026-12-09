# Práctica 1: de un texto a sus embeddings

Vamos a recorrer el camino desde una frase hasta una búsqueda semántica. Los scripts están disponibles como apoyo; en [la guía para alumnos](README_ALUMNOS.md) tienes los pasos y pistas para desarrollar una solución propia.

## 1. Preparar el entorno

Abre la terminal en `NoSql_day2/practica_api_key/practica_1` y ejecuta:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp -n .env.example .env
```

En Windows activa el entorno con `.venv\Scripts\activate`. Abre `.env` y sustituye `PEGA_AQUI_TU_API_KEY` por la clave que te facilite el docente. No subas ese archivo ni pegues la clave en capturas o notebooks. Si ya tenías `.env`, edítalo sin sobrescribirlo. El programa carga este archivo con `python-dotenv`; si la terminal ya tiene definida `GEMINI_API_KEY`, prevalece ese valor.

No es necesario ejecutar `gcloud` para estas tres prácticas. Las llamadas utilizan Gemini Developer API y consumen la cuota asociada a la clave.

## 2. Ver unidades visuales y chunks

```bash
python 01_tokens.py
python 02_chunks.py
python 03_embeddings.py --ver tokens
python 03_embeddings.py --ver chunks
```

Las palabras y signos que ves son **unidades visuales**, no los tokens reales del modelo. El script agrupa las unidades en chunks con solapamiento. Estas vistas son locales y no realizan llamadas a la API.

## 3. Crear embeddings

```bash
python 03_embeddings.py --ver embeddings
python 03_embeddings.py --ver todo
python 03_embeddings.py --ver embeddings --completo
```

Cada chunk genera una petición a `gemini-embedding-001` y recibe un vector de 3072 números. El embedding representa el texto completo enviado; no se construye concatenando un vector mostrado por cada token. Cada ejecución guarda la respuesta JSON original en una nueva carpeta `resultados_embeddings/ejecucion_...`. Abre uno de esos archivos y busca `embedding.values`. La API puede no devolver recuento de tokens o información de truncado; en ese caso se muestra `no disponible`.

Puedes experimentar con `--texto "Tu frase aquí"`, `--tamano 8` y `--solapamiento 2`.

## 4. Comparar y buscar

```bash
python 04_similitud.py
python 04_similitud.py --chunks
python embed_and_search.py --query "¿Dónde guardo imágenes y archivos?"
```

El cuarto script compara cada par usando el coseno, la distancia `1 - coseno` y el ángulo. El último genera embeddings de documentos y de la pregunta y ordena los resultados. El modelo devuelve vectores, no una respuesta redactada. Cada ejecución vuelve a llamar a la API y puede consumir cuota o generar costes.

Si aparece un error, el programa muestra el detalle devuelto por Google. Con 401/403, revisa la clave, su acceso a Gemini API y las restricciones del proyecto; con 402, revisa la facturación; con 429, comprueba la cuota o espera antes de repetir. Antes de compartir un error, elimina credenciales, identificadores y cualquier información sensible.
