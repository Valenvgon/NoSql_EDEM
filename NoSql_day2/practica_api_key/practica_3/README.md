# Práctica 3: búsqueda de imágenes y texto

Vamos a representar textos e imágenes con `gemini-embedding-2` y recuperar ambos tipos a partir de una pregunta escrita. Se utiliza un índice local y NumPy para la comparación; esta práctica no necesita BigQuery.

## 1. Preparar el entorno

En `NoSql_day2/practica_api_key/practica_3`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp -n .env.example .env
```

En Windows activa el entorno con `.venv\Scripts\activate`. Abre `.env` y sustituye `PEGA_AQUI_TU_API_KEY` por la clave del docente. Si ya existe, edítalo sin sobrescribirlo. La variable de la terminal tiene prioridad sobre el archivo. No subas la clave a GitHub ni la escribas en el notebook.

Usamos Gemini Developer API, no una región de Vertex AI. Comprueba que la clave tenga acceso a `gemini-embedding-2`. Los textos y las imágenes se envían a Google; utiliza material autorizado. Cada petición consume cuota y puede generar costes.

## 2. Revisar los datos

Abre `datos/textos.json`: hay frases sobre un gato, el mar y el pan. En `datos/imagenes_ejemplo/` encontrarás imágenes de los mismos temas. Los textos y los bytes reales de cada imagen se envían por separado al modelo. El nombre del archivo no se usa como descripción de la imagen.

## 3. Generar el índice

```bash
python indexar.py
```

El programa hace una petición por texto y por imagen, genera vectores de 768 dimensiones y guarda un `indice.json` en una carpeta nueva dentro de `resultados/`. Copia la ruta que imprime en pantalla para el siguiente paso. No mezcles estos vectores con los de `gemini-embedding-001` de las prácticas 1 y 2.

## 4. Preguntar y comparar

Sustituye la ruta por la que se imprimió en el paso anterior:

```bash
python buscar.py --indice "resultados/indice_EJEMPLO/indice.json" --pregunta "¿Dónde hay un gato?" --top-k 5
```

Se genera un embedding de la pregunta y se compara con los vectores guardados. La salida ordena textos e imágenes por similitud coseno; una distancia menor significa mayor proximidad. ¿Aparecen el texto y la imagen del gato cerca de los primeros resultados? Prueba también con una playa o una panadería.

## 5. Probar tus imágenes

Añade imágenes PNG, JPEG o WebP a `datos/mis_imagenes/`. Ajusta `datos/textos.json` si quieres y crea otro índice:

```bash
python indexar.py --imagenes datos/mis_imagenes
```

Vuelve a ejecutar `buscar.py` con la ruta del índice nuevo. Usa contenido autorizado; el límite local por imagen de la práctica es de 8 MB. Si mueves o modificas una imagen después de indexarla, vuelve a crear el índice.

## 6. Explorar el notebook

Ejecuta `jupyter lab`, abre `practica_multimodal.ipynb`, selecciona el kernel del entorno y ejecuta sus celdas en orden. Podrás ver las imágenes recuperadas. La celda de indexación hace nuevas peticiones cada vez que la ejecutas.

Si aparece un error 401/403, comprueba la clave y el acceso al modelo; con 429 revisa cuota y límites. No compartas la clave al pedir ayuda.
