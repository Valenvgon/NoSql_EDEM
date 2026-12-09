"""Pruebas locales con un cliente simulado; no hacen llamadas a Vertex AI."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from google.genai import types
from google.auth.credentials import AnonymousCredentials

import multimodal as m


def unit_vector(position):
    result = [0.0] * m.DIMENSIONS
    result[position] = 1.0
    return result


class FakeModels:
    def __init__(self):
        self.calls = []

    def embed_content(self, *, model, contents, config):
        self.calls.append((model, contents, config))
        part = contents[0].parts[0]
        if part.text:
            position = 0 if "gato" in part.text.lower() else 1
        else:
            position = 0
        return SimpleNamespace(embeddings=[SimpleNamespace(values=unit_vector(position))])


class MultimodalTests(unittest.TestCase):
    def test_formato_texto_imagen_y_consulta(self):
        models = FakeModels()
        client = SimpleNamespace(models=models)
        m.vector_texto(client, "Gato doméstico")
        m.vector_texto(client, "¿Dónde hay un gato?", consulta=True)
        vector, digest = m.vector_imagen(client, m.ROOT / "datos/imagenes_ejemplo/gato.png")
        self.assertEqual(len(vector), 768)
        self.assertEqual(len(digest), 64)
        self.assertEqual(models.calls[0][1][0].parts[0].text, "title: none | text: Gato doméstico")
        self.assertEqual(models.calls[1][1][0].parts[0].text, "task: search result | query: ¿Dónde hay un gato?")
        image_parts = models.calls[2][1][0].parts
        self.assertEqual(len(image_parts), 1)
        self.assertIsNone(image_parts[0].text)
        self.assertEqual(image_parts[0].inline_data.mime_type, "image/png")
        self.assertTrue(image_parts[0].inline_data.data)
        self.assertTrue(all(call[0] == m.MODEL and call[2].output_dimensionality == 768 for call in models.calls))

    def test_indice_y_busqueda_de_texto_e_imagen(self):
        client = SimpleNamespace(models=FakeModels())
        image = m.ROOT / "datos/imagenes_ejemplo/gato.png"
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = m.crear_indice(client, ["Un gato", "Olas de mar"], [image], Path(carpeta))
            indice = m.cargar_indice(ruta)
            resultados = m.buscar(indice, unit_vector(0), top_k=3)
            self.assertEqual([x["tipo"] for x in resultados], ["texto", "imagen", "texto"])
            self.assertAlmostEqual(resultados[0]["distancia"], 0)
            self.assertAlmostEqual(resultados[-1]["distancia"], 1)
            self.assertEqual(m.estado_imagen(resultados[1]), "original")
            self.assertEqual(len(client.models.calls), 3)
            with self.assertRaises(ValueError):
                m.buscar(indice, [0.0] * 768)
            second = m.crear_indice(client, ["Un gato"], [image], Path(carpeta))
            self.assertNotEqual(ruta.parent, second.parent)
            self.assertTrue(ruta.exists())

    def test_validacion_antes_de_peticion(self):
        client = SimpleNamespace(models=FakeModels())
        with tempfile.TemporaryDirectory() as carpeta:
            with self.assertRaises(ValueError):
                m.crear_indice(client, ["Texto"], [Path(carpeta) / "ausente.png"], Path(carpeta))
            self.assertEqual(len(client.models.calls), 0)
            invalido = Path(carpeta) / "datos.json"
            invalido.write_text(json.dumps({"modelo": "otro", "dimensiones": 768, "elementos": []}))
            with self.assertRaises(ValueError):
                m.cargar_indice(invalido)

    def test_endpoint_multirregional_y_notebook(self):
        with patch.dict(os.environ, {"GOOGLE_CLOUD_PROJECT": "proyecto-prueba-123"}, clear=True), \
             patch.object(m, "load_dotenv"), patch.object(m.genai, "Client") as client:
            m.conectar()
            self.assertEqual(client.call_args.kwargs["location"], "eu")
            self.assertTrue(client.call_args.kwargs["vertexai"])
        notebook = json.loads((m.ROOT / "practica_multimodal.ipynb").read_text())
        for cell in notebook["cells"]:
            if cell["cell_type"] == "code":
                compile("".join(cell["source"]), "<notebook>", "exec")

    def test_sdk_real_con_transporte_simulado(self):
        client = m.genai.Client(
            vertexai=True, project="proyecto-prueba-123", location="eu",
            credentials=AnonymousCredentials(), http_options=types.HttpOptions(api_version="v1"),
        )
        response = SimpleNamespace(body=json.dumps({"embedding": {"values": unit_vector(0)}}), headers={})
        with patch.object(client._api_client, "request", return_value=response) as request:
            m.vector_texto(client, "una playa", consulta=True)
            method, path, body, _ = request.call_args.args
            self.assertEqual(method, "post")
            self.assertTrue(path.endswith("gemini-embedding-2:embedContent"))
            self.assertEqual(body["content"]["parts"][0]["text"], "task: search result | query: una playa")
            self.assertEqual(body["embedContentConfig"]["outputDimensionality"], 768)
            m.vector_imagen(client, m.ROOT / "datos/imagenes_ejemplo/gato.png")
            image_part = request.call_args.args[2]["content"]["parts"][0]
            self.assertIn("inlineData", image_part)
            self.assertNotIn("text", image_part)
        self.assertEqual(client._api_client._http_options.base_url, "https://aiplatform.eu.rep.googleapis.com/")

    def test_notebook_completo_con_modelo_simulado(self):
        client = SimpleNamespace(models=FakeModels())
        notebook = json.loads((m.ROOT / "practica_multimodal.ipynb").read_text())
        image_module = SimpleNamespace(display=lambda *_: None, Image=lambda **_: None)
        original_create = m.crear_indice
        with tempfile.TemporaryDirectory() as carpeta:
            def crear_temporal(cliente, textos, imagenes):
                return original_create(cliente, textos, imagenes, Path(carpeta))
            with patch.dict(sys.modules, {"IPython": SimpleNamespace(display=image_module), "IPython.display": image_module}), \
                 patch.object(m, "conectar", return_value=client), patch.object(m, "crear_indice", side_effect=crear_temporal):
                namespace = {}
                for cell in notebook["cells"]:
                    if cell["cell_type"] == "code":
                        exec(compile("".join(cell["source"]), "<notebook>", "exec"), namespace)
        self.assertEqual(len(client.models.calls), 7)  # 3 textos, 3 imágenes y 1 pregunta.
        self.assertEqual(len(namespace["resultados"]), 5)


if __name__ == "__main__":
    unittest.main()
