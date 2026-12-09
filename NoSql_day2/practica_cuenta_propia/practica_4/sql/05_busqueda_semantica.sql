-- Sustituye TU_PROYECTO y edita la pregunta. Ejecuta todo el script en europe-west1.
-- La consulta de la pregunta hace una petición a Vertex AI y puede generar costes.
DECLARE pregunta STRING DEFAULT '¿Dónde puedo guardar fotografías y archivos?';

ASSERT (SELECT COUNT(*) FROM `test-project-data-485419.practica_embeddings.chunks_embeddings`) > 0
  AS 'No hay embeddings guardados. Ejecuta y revisa primero 03_generar_embeddings.sql.';

-- La pregunta utiliza el mismo modelo y las mismas 768 dimensiones que el corpus.
CREATE TEMP TABLE vector_pregunta AS
SELECT * FROM AI.GENERATE_EMBEDDING(
  MODEL `test-project-data-485419.practica_embeddings.modelo_embeddings`,
  (SELECT pregunta AS content),
  STRUCT('RETRIEVAL_QUERY' AS task_type, 768 AS output_dimensionality)
);

-- Evita devolver una lista vacía silenciosamente si la generación ha fallado.
ASSERT (
  SELECT COUNT(*) FROM vector_pregunta
  WHERE status = '' AND ARRAY_LENGTH(embedding) = 768
    AND JSON_VALUE(statistics, '$.truncated') = 'false'
    AND NOT EXISTS (SELECT 1 FROM UNNEST(embedding) AS v WHERE v IS NULL OR IS_NAN(v) OR IS_INF(v))
    AND EXISTS (SELECT 1 FROM UNNEST(embedding) AS v WHERE v != 0)
) = 1 AS 'No se pudo generar un embedding válido para la pregunta; revisa Vertex AI y sus permisos.';

-- Búsqueda exacta por fuerza bruta, adecuada para esta colección pequeña.
SELECT base.documento, base.pagina, base.posicion, base.chunk_id, base.texto,
  distance AS distancia_coseno,
  1 - distance AS similitud_coseno
FROM VECTOR_SEARCH(
  TABLE `test-project-data-485419.practica_embeddings.chunks_embeddings`,
  'embedding',
  (SELECT embedding FROM vector_pregunta),
  top_k => 5,
  distance_type => 'COSINE',
  options => '{"use_brute_force":true}'
)
ORDER BY distancia_coseno;