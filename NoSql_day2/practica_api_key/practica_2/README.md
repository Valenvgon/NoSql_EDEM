# Práctica 2: matriz de similitud semántica

Generaremos un embedding por frase y usaremos NumPy para comparar todos los pares mediante similitud coseno. Después veremos el resultado como matriz interactiva.

## 1. Preparar el entorno

En `NoSql_day2/practica_api_key/practica_2`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp -n .env.example .env
jupyter lab
```

En Windows activa el entorno con `.venv\Scripts\activate`. Antes de ejecutar el notebook, abre `.env` y sustituye el valor de `GEMINI_API_KEY` por la clave facilitada por el docente. Cada práctica tiene su propio `.env`; no lo compartas ni lo subas a Git. Si la variable ya está en la terminal, esta tiene prioridad. Si ya tenías `.env`, consérvalo y edítalo sin sobrescribirlo.

## 2. Generar los vectores

Abre `semantic_similarity.ipynb`, selecciona el kernel del entorno y ejecuta las celdas en orden. Encontrarás frases de tres familias: mar, espacio y pan. Modifícalas o añade palabras para experimentar.

La celda de generación envía una petición por texto a `gemini-embedding-001`, con la tarea `SEMANTIC_SIMILARITY`. La respuesta de cada texto se guarda tal cual en `resultados/ejecucion_.../respuesta_001.json`, junto con `textos.json`. La forma esperada para nueve textos es `(9, 3072)`. Reejecutar esa celda consume cuota y puede generar costes.

## 3. Interpretar la matriz

La siguiente celda normaliza cada vector y calcula el producto entre todas las parejas. Comprueba que la matriz es simétrica y que su diagonal está cerca de 1. Observa si las frases de la misma familia tienen puntuaciones más altas y busca excepciones.

La escala `relativa` resalta las diferencias entre parejas de esta ejecución; `fija` utiliza el intervalo de -1 a 1. Los colores no cambian las puntuaciones. El cuaderno exporta el mapa interactivo a HTML y la matriz numérica a CSV en la carpeta de resultados.

**Para pensar:** ¿dos textos de temas distintos pueden tener puntuaciones positivas y parecidas? ¿Qué ocurre si cambias la redacción de una frase? La similitud refleja la geometría del modelo, no una probabilidad ni una regla universal.

Si obtienes un 401/403, revisa la clave y su acceso; con 429 revisa la cuota. Si el notebook mantiene una configuración anterior, reinicia el kernel y vuelve a ejecutar las celdas en orden.
