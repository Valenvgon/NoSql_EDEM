-- Sustituye TU_PROYECTO. Ejecuta cada bloque por separado en BigQuery.

-- 1. Corpus: cada fila es un fragmento con su procedencia.
SELECT documento, pagina, posicion, chunk_id, texto
FROM `test-project-data-485419.practica_embeddings.chunks_originales`
ORDER BY documento, pagina, posicion;

-- 2. Cobertura: cuántos fragmentos tienen un vector guardado.
SELECT COUNT(*) AS chunks,
  COUNTIF(e.chunk_id IS NOT NULL) AS con_embedding,
  COUNTIF(e.chunk_id IS NULL) AS pendientes
FROM `test-project-data-485419.practica_embeddings.chunks_originales` AS c
LEFT JOIN `test-project-data-485419.practica_embeddings.chunks_embeddings` AS e
  ON c.chunk_id = e.chunk_id;

-- 3. Longitud del vector, sus primeras cinco coordenadas y metadatos.
SELECT documento, pagina, posicion, ARRAY_LENGTH(embedding) AS dimensiones,
  ARRAY(SELECT coordenada FROM UNNEST(embedding) AS coordenada WITH OFFSET AS i
        WHERE i < 5 ORDER BY i) AS primeras_coordenadas,
  modelo, generado_en
FROM `test-project-data-485419.practica_embeddings.chunks_embeddings`
ORDER BY documento, pagina, posicion;

-- 4. Diagnóstico de todos los intentos: revisa motivo, estado y estadísticas.
SELECT documento, pagina, chunk_id, motivo, estado, estadisticas, intentado_en
FROM `test-project-data-485419.practica_embeddings.intentos_embeddings`
ORDER BY intentado_en DESC, documento, pagina;
