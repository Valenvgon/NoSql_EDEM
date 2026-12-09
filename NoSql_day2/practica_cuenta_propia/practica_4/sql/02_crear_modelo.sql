-- Sustituye TU_PROYECTO. La conexión practica_vertex debe existir en europe-west1
-- y su cuenta de servicio debe disponer de roles/aiplatform.user en el proyecto.
-- Es una referencia de BigQuery al modelo gestionado; no entrena el modelo.
CREATE MODEL IF NOT EXISTS `test-project-data-485419.practica_embeddings.modelo_embeddings`
REMOTE WITH CONNECTION `test-project-data-485419.europe-west1.practica_vertex`
OPTIONS (ENDPOINT = 'gemini-embedding-001');

-- Si ya existía, comprueba en los detalles del modelo que su endpoint y
-- conexión sean los esperados. IF NOT EXISTS no cambia su configuración.
