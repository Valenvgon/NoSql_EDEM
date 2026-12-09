-- Sustituye TU_PROYECTO y ejecuta el script completo en europe-west1.
-- Cada ejecución intenta como máximo 100 chunks sin embedding válido.
-- La llamada a Vertex AI puede generar costes. Repite para lotes posteriores.
-- Por defecto se omiten los chunks que ya fallaron, para avanzar con los demás.
-- Cambia a TRUE solo después de investigar y corregir los fallos anteriores.
DECLARE reintentar_fallidos BOOL DEFAULT FALSE;

CREATE TEMP TABLE pendientes AS
SELECT
  c.chunk_id, c.documento_id, c.documento, c.pagina, c.posicion,
  c.texto AS content, c.documento AS title
FROM `test-project-data-485419.practica_embeddings.chunks_originales` AS c
WHERE NOT EXISTS (
  SELECT 1 FROM `test-project-data-485419.practica_embeddings.chunks_embeddings` AS e
  WHERE e.chunk_id = c.chunk_id
)
AND (
  reintentar_fallidos OR NOT EXISTS (
    SELECT 1 FROM `test-project-data-485419.practica_embeddings.intentos_embeddings` AS i
    WHERE i.chunk_id = c.chunk_id AND i.motivo != 'OK'
  )
)
ORDER BY c.documento, c.pagina, c.posicion
LIMIT 100;

IF (SELECT COUNT(*) FROM pendientes) > 0 THEN
  -- RETRIEVAL_DOCUMENT es para los textos del corpus, no para la pregunta.
  CREATE TEMP TABLE generados AS
  SELECT *
  FROM AI.GENERATE_EMBEDDING(
    MODEL `test-project-data-485419.practica_embeddings.modelo_embeddings`,
    (SELECT * FROM pendientes),
    STRUCT('RETRIEVAL_DOCUMENT' AS task_type, 768 AS output_dimensionality)
  );

  -- Guarda el diagnóstico aunque la consulta haya terminado sin fallar.
  INSERT INTO `test-project-data-485419.practica_embeddings.intentos_embeddings`
    (chunk_id, documento, pagina, estado, motivo, estadisticas, intentado_en)
  SELECT chunk_id, documento, pagina, status,
    CASE
      WHEN status IS NULL OR status != '' THEN 'Error del modelo'
      WHEN JSON_VALUE(statistics, '$.truncated') IS NULL THEN 'Sin información de truncado'
      WHEN JSON_VALUE(statistics, '$.truncated') != 'false' THEN 'Texto truncado'
      WHEN embedding IS NULL OR ARRAY_LENGTH(embedding) != 768 THEN 'Dimensión inválida'
      WHEN EXISTS (SELECT 1 FROM UNNEST(embedding) AS v WHERE v IS NULL OR IS_NAN(v) OR IS_INF(v))
        THEN 'Vector con valores no válidos'
      WHEN NOT EXISTS (SELECT 1 FROM UNNEST(embedding) AS v WHERE v != 0)
        THEN 'Vector nulo'
      ELSE 'OK'
    END,
    statistics, CURRENT_TIMESTAMP()
  FROM generados;

  INSERT INTO `test-project-data-485419.practica_embeddings.chunks_embeddings`
    (chunk_id, documento_id, documento, pagina, posicion, texto, embedding,
     modelo, dimensiones, generado_en)
  SELECT g.chunk_id, g.documento_id, g.documento, g.pagina, g.posicion,
    g.content, g.embedding, 'gemini-embedding-001', 768, CURRENT_TIMESTAMP()
  FROM generados AS g
  WHERE g.status = ''
    AND JSON_VALUE(g.statistics, '$.truncated') = 'false'
    AND ARRAY_LENGTH(g.embedding) = 768
    AND NOT EXISTS (SELECT 1 FROM UNNEST(g.embedding) AS v WHERE v IS NULL OR IS_NAN(v) OR IS_INF(v))
    AND EXISTS (SELECT 1 FROM UNNEST(g.embedding) AS v WHERE v != 0)
    AND NOT EXISTS (
      SELECT 1 FROM `test-project-data-485419.practica_embeddings.chunks_embeddings` AS e
      WHERE e.chunk_id = g.chunk_id
    );

  SELECT documento, pagina, status, statistics,
    ARRAY_LENGTH(embedding) AS dimensiones
  FROM generados
  ORDER BY documento, pagina;
ELSE
  SELECT 'No hay chunks pendientes de generar.' AS mensaje;
END IF;
