"""Sube ficheros, prepara chunks en BigQuery y genera embeddings por documento."""
import argparse
import uuid
from pathlib import Path

from google.cloud import bigquery, storage

from comun import config, ids, query


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivos", nargs="+", type=Path, help="Uno o varios PDF y TXT locales")
    args = parser.parse_args()
    for path in args.archivos:
        if not path.is_file() or path.suffix.lower() not in (".pdf", ".txt"):
            parser.error(f"Archivo PDF/TXT no válido: {path}")
    c = config()
    dataset, connection = ids(c)
    bq = bigquery.Client(project=c["GOOGLE_CLOUD_PROJECT"], location=c["GOOGLE_CLOUD_LOCATION"])
    bucket = storage.Client(project=c["GOOGLE_CLOUD_PROJECT"]).bucket(c["GCS_BUCKET"])
    query(bq, f"""CREATE MODEL IF NOT EXISTS `{dataset}.modelo_embeddings`
      REMOTE WITH CONNECTION `{connection}` OPTIONS(ENDPOINT = 'gemini-embedding-001')""")
    query(bq, f"""CREATE TABLE IF NOT EXISTS `{dataset}.chunks_embeddings` (
      uri STRING, generation INT64, chunk_id INT64, pagina_inicio INT64,
      pagina_fin INT64, content STRING, embedding ARRAY<FLOAT64>,
      modelo STRING, procesado TIMESTAMP)""")
    for path in args.archivos:
        # El nombre es la identidad: volver a ingerirlo reemplaza sus chunks.
        blob = bucket.blob(f"{'pdf' if path.suffix.lower() == '.pdf' else 'txt'}/{path.name}")
        blob.upload_from_filename(str(path), content_type="application/pdf" if path.suffix.lower() == ".pdf" else "text/plain; charset=utf-8")
        blob.reload()
        uri = f"gs://{bucket.name}/{blob.name}"
        print(f"Subido: {uri} (generación {blob.generation})", flush=True)
        if path.suffix.lower() == ".pdf":
            # OBJ.LIST delega la lectura a la conexión y limita el procesamiento al fichero.
            rows = query(bq, f"""SELECT chunk_id, start_page, end_page, content, status, generation
                FROM AI.CHUNK_DOCUMENT(
                  (SELECT ref FROM OBJ.LIST('gs://{bucket.name}/pdf/*', '{connection}') WHERE uri = @uri),
                  connection_id => '{connection}', chunk_size => 400)""",
                [bigquery.ScalarQueryParameter("uri", "STRING", uri)])
            if any(row.status != "" for row in rows):
                raise RuntimeError(f"Error al procesar PDF: {[row.status for row in rows if row.status]}")
            if any(int(row.generation) != int(blob.generation) for row in rows):
                raise RuntimeError("La versión del PDF cambió durante el procesamiento; repite la ingesta.")
            chunks = [(row.chunk_id, row.start_page, row.end_page, row.content) for row in rows if row.content and row.content.strip()]
        else:
            # UTF-8 estricto; no se aplica el layout parser a TXT.
            text = blob.download_as_bytes(if_generation_match=int(blob.generation)).decode("utf-8")
            rows = query(bq, """WITH words AS (
              SELECT word, pos FROM UNNEST(SPLIT(REGEXP_REPLACE(TRIM(@text), r'\\s+', ' '), ' ')) word WITH OFFSET pos
              WHERE word != '')
              SELECT DIV(pos, 200) + 1 AS chunk_id, STRING_AGG(word, ' ' ORDER BY pos) AS content
              FROM words GROUP BY chunk_id ORDER BY chunk_id""", [bigquery.ScalarQueryParameter("text", "STRING", text)])
            chunks = [(row.chunk_id, None, None, row.content) for row in rows]
        if not chunks:
            raise RuntimeError(f"No se extrajo texto de {uri}; se conservan los embeddings anteriores.")
        staging = f"{dataset}.staging_{uuid.uuid4().hex}"
        schema = [bigquery.SchemaField("uri", "STRING"), bigquery.SchemaField("generation", "INTEGER"),
                  bigquery.SchemaField("chunk_id", "INTEGER"), bigquery.SchemaField("pagina_inicio", "INTEGER"),
                  bigquery.SchemaField("pagina_fin", "INTEGER"), bigquery.SchemaField("content", "STRING")]
        data = [dict(uri=uri, generation=int(blob.generation), chunk_id=i, pagina_inicio=start, pagina_fin=end, content=content)
                for i, start, end, content in chunks]
        try:
            bq.load_table_from_json(data, staging, job_config=bigquery.LoadJobConfig(schema=schema, write_disposition="WRITE_EMPTY")).result()
            # No se sustituye la versión anterior si falla o se trunca algún embedding.
            query(bq, f"""CREATE TEMP TABLE generados AS
              SELECT * FROM AI.GENERATE_EMBEDDING(MODEL `{dataset}.modelo_embeddings`,
                (SELECT * FROM `{staging}`),
                STRUCT('RETRIEVAL_DOCUMENT' AS task_type, 768 AS output_dimensionality));
              ASSERT (SELECT COUNT(*) > 0 AND COUNTIF(status IS NULL OR status != '' OR embedding IS NULL
                OR ARRAY_LENGTH(embedding) != 768 OR COALESCE(JSON_VALUE(statistics, '$.truncated'), 'true') != 'false') = 0 FROM generados)
                AS 'Embeddings fallidos o truncados; no se reemplazan los anteriores';
              BEGIN TRANSACTION;
              DELETE FROM `{dataset}.chunks_embeddings` WHERE uri = @uri;
              INSERT INTO `{dataset}.chunks_embeddings`
                (uri, generation, chunk_id, pagina_inicio, pagina_fin, content, embedding, modelo, procesado)
              SELECT uri, generation, chunk_id, pagina_inicio, pagina_fin, content, embedding,
                'gemini-embedding-001', CURRENT_TIMESTAMP() FROM generados;
              COMMIT TRANSACTION;""", [bigquery.ScalarQueryParameter("uri", "STRING", uri)])
        finally:
            bq.delete_table(staging, not_found_ok=True)
        print(f"Indexados {len(chunks)} chunks de {uri}", flush=True)


if __name__ == "__main__":
    main()
