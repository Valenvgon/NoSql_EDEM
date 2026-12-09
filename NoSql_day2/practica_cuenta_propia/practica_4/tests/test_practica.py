"""Pruebas locales; no necesitan credenciales ni crean recursos en Google Cloud."""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cargar_chunks
import preparar_pdf


class FragmentacionTests(unittest.TestCase):
    def test_fragmentos_con_solapamiento_y_puntuacion(self):
        self.assertEqual(
            preparar_pdf.fragmentar("Uno, dos tres cuatro cinco.", 3, 1),
            ["Uno, dos tres", "tres cuatro cinco."],
        )
        self.assertEqual(preparar_pdf.fragmentar(" \n ", 3, 0), [])
        with self.assertRaises(ValueError):
            preparar_pdf.fragmentar("texto", 3, 3)

    def test_pdf_con_texto_y_pagina_vacia(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "ejemplo.pdf"
            writer = PdfWriter()
            pagina = writer.add_blank_page(width=200, height=200)
            font = writer._add_object(DictionaryObject({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }))
            pagina[NameObject("/Resources")] = DictionaryObject({
                NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
            })
            contenido = DecodedStreamObject()
            contenido.set_data(b"BT /F1 12 Tf 10 100 Td (Texto de prueba para alumnos.) Tj ET")
            pagina[NameObject("/Contents")] = writer._add_object(contenido)
            writer.add_blank_page(width=200, height=200)
            with ruta.open("wb") as archivo:
                writer.write(archivo)
            with contextlib.redirect_stderr(io.StringIO()) as errores:
                primero = preparar_pdf.preparar([ruta], 4, 1)
            segundo = preparar_pdf.preparar([ruta], 4, 1)
            self.assertIn("página 2", errores.getvalue())
            self.assertEqual(primero, segundo)
            self.assertTrue(all(fila["pagina"] == 1 for fila in primero))
            self.assertIn("Texto de prueba", primero[0]["texto"])

    def test_corpus_incluido(self):
        rutas = sorted((ROOT / "datos" / "ejemplos").glob("*.txt"))
        registros = preparar_pdf.preparar(rutas, 100, 20)
        self.assertEqual(len(rutas), 4)
        self.assertGreaterEqual(len(registros), 8)
        self.assertEqual(len({fila["chunk_id"] for fila in registros}), len(registros))
        self.assertTrue(all(fila["pagina"] is None for fila in registros))

    def test_cli_prepara_jsonl_sin_sobrescribir(self):
        with tempfile.TemporaryDirectory() as carpeta:
            salida = Path(carpeta) / "chunks.jsonl"
            comando = [sys.executable, str(ROOT / "scripts" / "preparar_pdf.py"),
                       "--ejemplos", "--salida", str(salida)]
            primera = subprocess.run(comando, capture_output=True, text=True, check=True)
            original = salida.read_bytes()
            self.assertIn("12 chunks", primera.stdout)
            self.assertEqual(len(original.splitlines()), 12)
            segunda = subprocess.run(comando, capture_output=True, text=True)
            self.assertNotEqual(segunda.returncode, 0)
            self.assertEqual(salida.read_bytes(), original)

    def test_pdf_invalido_tiene_error_legible(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "invalido.pdf"
            ruta.write_bytes(b"no es un PDF")
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaisesRegex(ValueError, "No se puede leer"):
                preparar_pdf.paginas_archivo(ruta)


class CargaTests(unittest.TestCase):
    def test_validacion_y_merge_sin_reemplazar(self):
        fila = {"chunk_id": "id", "documento_id": "doc", "documento": "ejemplo.txt",
                "pagina": None, "posicion": 1, "texto": "Texto de prueba"}
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "chunks.jsonl"
            ruta.write_text(json.dumps(fila) + "\n", encoding="utf-8")
            cliente = MagicMock()
            cliente.query.return_value.num_dml_affected_rows = 1
            config = {"GOOGLE_CLOUD_PROJECT": "proyecto-prueba-123", "BIGQUERY_DATASET": "practica_embeddings"}
            with patch.dict(os.environ, config, clear=True), patch.object(sys, "argv", ["cargar_chunks.py", "--archivo", str(ruta)]), \
                 patch.object(cargar_chunks, "load_dotenv"), patch.object(cargar_chunks.bigquery, "Client", return_value=cliente):
                cargar_chunks.main()
            consulta = cliente.query.call_args.args[0]
            self.assertEqual(cliente.query.call_args.kwargs["location"], "europe-west1")
            self.assertEqual(cliente.load_table_from_file.call_args.kwargs["location"], "europe-west1")
            self.assertIn("WHEN NOT MATCHED", consulta)
            self.assertNotIn("TRUNCATE", consulta)
            temporal = cliente.load_table_from_file.call_args.args[1]
            self.assertIn("._carga_", temporal)
            cliente.delete_table.assert_called_once_with(temporal, not_found_ok=True)
            ruta.write_text((json.dumps(fila) + "\n") * 2, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicado"):
                cargar_chunks.validar_jsonl(ruta)

    def test_fallo_de_carga_no_borra_la_tabla_de_diagnostico(self):
        fila = {"chunk_id": "id", "documento_id": "doc", "documento": "ejemplo.txt",
                "pagina": None, "posicion": 1, "texto": "Texto de prueba"}
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "chunks.jsonl"
            ruta.write_text(json.dumps(fila) + "\n", encoding="utf-8")
            cliente = MagicMock()
            cliente.query.return_value.result.side_effect = RuntimeError("fallo simulado")
            with patch.dict(os.environ, {"GOOGLE_CLOUD_PROJECT": "proyecto-prueba-123"}), \
                 patch.object(sys, "argv", ["cargar_chunks.py", "--archivo", str(ruta)]), \
                 patch.object(cargar_chunks, "load_dotenv"), \
                 patch.object(cargar_chunks.bigquery, "Client", return_value=cliente), \
                 contextlib.redirect_stderr(io.StringIO()) as errores:
                with self.assertRaises(SystemExit):
                    cargar_chunks.main()
            cliente.delete_table.assert_not_called()
            self.assertIn("_carga_", errores.getvalue())


if __name__ == "__main__":
    unittest.main()
