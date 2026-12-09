"""Comprobaciones sin red ni credenciales reales."""

import contextlib
import io
import json
import os
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "practica_1"))
sys.path.insert(0, str(ROOT / "practica_2"))
import lab_utils
import semantic_utils


class FakeResponse:
    def __init__(self, vector):
        self.content = json.dumps({"embedding": {"values": vector}}).encode()

    def json(self):
        return json.loads(self.content)

    def raise_for_status(self):
        pass


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.calls = []

    def post(self, url, json, timeout):
        self.calls.append((url, json, timeout))
        index = 0 if "gato" in json["content"]["parts"][0]["text"].lower() else 1
        vector = [0.0] * 3072
        vector[index] = 1.0
        return FakeResponse(vector)


class ApiKeyTests(unittest.TestCase):
    def test_sin_clave_falla_y_vistas_locales_funcionan(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SystemExit):
                lab_utils.connect()
            with patch.object(sys, "argv", ["03_embeddings.py", "--ver", "tokens"]), \
                 contextlib.redirect_stdout(io.StringIO()) as out:
                runpy.run_path(str(ROOT / "practica_1/03_embeddings.py"), run_name="__main__")
            self.assertIn("Vista local", out.getvalue())

    def test_peticion_y_json_original_de_chunks(self):
        session = FakeSession()
        with tempfile.TemporaryDirectory() as output, \
             patch.dict(os.environ, {"GEMINI_API_KEY": "clave-falsa"}, clear=True), \
             patch.object(lab_utils.requests, "Session", return_value=session), \
             patch.object(sys, "argv", ["03_embeddings.py", "--texto", "Un gato", "--salida", output]), \
             contextlib.redirect_stdout(io.StringIO()) as out:
            runpy.run_path(str(ROOT / "practica_1/03_embeddings.py"), run_name="__main__")
            files = list(Path(output).glob("ejecucion_*/chunk_001.json"))
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0].read_bytes(), FakeResponse([1.0] + [0.0] * 3071).content)
            self.assertNotIn("clave-falsa", out.getvalue())
        self.assertEqual(session.headers["x-goog-api-key"], "clave-falsa")
        url, body, _ = session.calls[0]
        self.assertEqual(url, "https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:embedContent")
        self.assertEqual(body["taskType"], "RETRIEVAL_DOCUMENT")
        self.assertEqual(body["outputDimensionality"], 3072)
        self.assertNotIn("clave-falsa", url)

    def test_matriz_y_json_original(self):
        session = FakeSession()
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(semantic_utils, "BASE_DIR", Path(tmp)), \
             patch.object(semantic_utils, "load_dotenv"), \
             patch.dict(os.environ, {"GEMINI_API_KEY": "clave-falsa"}, clear=True), \
             patch.object(semantic_utils.requests, "Session", return_value=session), \
             contextlib.redirect_stdout(io.StringIO()):
            vectors, output = semantic_utils.generar_embeddings(["Un gato", "Una playa"])
            scores = semantic_utils.matriz_similitud(vectors)
            self.assertEqual(vectors.shape, (2, 3072))
            self.assertTrue(np.allclose(scores, [[1, 0], [0, 1]]))
            self.assertEqual((output / "respuesta_001.json").read_bytes(), FakeResponse([1.0] + [0.0] * 3071).content)
            self.assertEqual(session.calls[0][1]["taskType"], "SEMANTIC_SIMILARITY")
            self.assertEqual(semantic_utils.mostrar_matriz(["Un gato", "Una playa"], scores, escala="relativa").data[0].z.shape, (2, 2))

    def test_error_http_muestra_detalle_sin_clave(self):
        session = FakeSession()
        session.headers["x-goog-api-key"] = "clave-falsa"
        response = requests.Response()
        response.status_code = 403
        response._content = json.dumps({"error": {"status": "PERMISSION_DENIED", "message": "clave-falsa denegada", "details": [{"reason": "API_KEY_SERVICE_BLOCKED"}]}}).encode()
        with patch.object(session, "post", return_value=response):
            with self.assertRaises(requests.HTTPError) as error:
                lab_utils.request_embedding(session, "texto")
        self.assertIn("HTTP 403", str(error.exception))
        self.assertIn("API_KEY_SERVICE_BLOCKED", str(error.exception))
        self.assertNotIn("clave-falsa", str(error.exception))

    def test_tipos_de_tarea_de_busqueda(self):
        session = FakeSession()
        with patch.dict(os.environ, {"GEMINI_API_KEY": "clave-falsa"}, clear=True), \
             patch.object(lab_utils.requests, "Session", return_value=session), \
             patch.object(sys, "argv", ["embed_and_search.py", "--query", "Un gato"]), \
             contextlib.redirect_stdout(io.StringIO()) as out:
            runpy.run_path(str(ROOT / "practica_1/embed_and_search.py"), run_name="__main__")
        self.assertIn("Resultados ordenados", out.getvalue())
        self.assertEqual([call[1]["taskType"] for call in session.calls],
                         ["RETRIEVAL_DOCUMENT"] * 3 + ["RETRIEVAL_QUERY"])

    def test_notebooks_sin_salidas_y_codigo_valido(self):
        for notebook in ROOT.glob("practica_*/*.ipynb"):
            with self.subTest(notebook=notebook.name):
                data = json.loads(notebook.read_text(encoding="utf-8"))
                for cell in data["cells"]:
                    if cell["cell_type"] == "code":
                        self.assertEqual(cell["outputs"], [])
                        compile("".join(cell["source"]), str(notebook), "exec")


if __name__ == "__main__":
    unittest.main()
