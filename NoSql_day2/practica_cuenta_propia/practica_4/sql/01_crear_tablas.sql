-- Selecciona europe-west1 en los ajustes de consulta de BigQuery.
-- Sustituye TU_PROYECTO por tu ID en todo el archivo.
-- Antes de ejecutar, crea el dataset practica_embeddings en europe-west1.

CREATE TABLE IF NOT EXISTS `test-project-data-485419.practica_embeddings.chunks_originales` (
  chunk_id STRING NOT NULL,
  documento_id STRING NOT NULL,
  documento STRING NOT NULL,
  pagina INT64,
  posicion INT64 NOT NULL,
  texto STRING NOT NULL
);

CREATE TABLE IF NOT EXISTS `test-project-data-485419.practica_embeddings.chunks_embeddings` (
  chunk_id STRING NOT NULL,
  documento_id STRING NOT NULL,
  documento STRING NOT NULL,
  pagina INT64,
  posicion INT64 NOT NULL,
  texto STRING NOT NULL,
  embedding ARRAY<FLOAT64>,
  modelo STRING NOT NULL,
  dimensiones INT64 NOT NULL,
  generado_en TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS `test-project-data-485419.practica_embeddings.intentos_embeddings` (
  chunk_id STRING NOT NULL,
  documento STRING NOT NULL,
  pagina INT64,
  estado STRING,
  motivo STRING NOT NULL,
  estadisticas JSON,
  intentado_en TIMESTAMP NOT NULL
);
