import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from cilvette.api import app
from cilvette.render import load


class ApiTests(unittest.TestCase):
    def setUp(self):
        data = tempfile.TemporaryDirectory()
        self.addCleanup(data.cleanup)
        config = patch.dict(os.environ, CILVETTE_DATA=data.name)
        config.start()
        self.addCleanup(config.stop)
        self.client = TestClient(app, base_url="http://localhost",
                                 headers={"X-Cilvette": "1"})
        self.path = f"/api/resumes/{uuid4()}"
        self.document = load(Path("tests/fixtures/short.json")).model_dump()

    def test_conflict_and_delete(self):
        def write(revision):
            return self.client.put(self.path, json=self.document, headers={"If-Match": str(revision)})

        self.assertEqual(write(0).json()["revision"], 1)
        self.assertEqual(write(0).json()["revision"], 1)
        self.document["name"] = "Changed"
        self.assertEqual(write(1).json()["revision"], 2)
        self.document["name"] = "Stale"
        self.assertEqual(write(1).status_code, 412)
        self.assertEqual(self.client.get(self.path).json()["document"]["name"], "Changed")
        self.assertEqual(self.client.delete(self.path, headers={"If-Match":"1"}).status_code, 412)
        self.assertEqual(self.client.delete(self.path, headers={"If-Match":"2"}).status_code, 200)
        self.assertEqual(self.client.get("/api/resumes").json(), [])

    def test_render_import(self):
        response = self.client.post("/api/render", json=self.document)
        self.assertTrue(response.content.startswith(b"%PDF"))
        result = self.client.post("/api/extract", content=response.content)
        self.assertIn("Sofía Müller", result.json()["text"])
        self.assertEqual(self.client.get("/api/resumes").json(), [])
        self.assertEqual(self.client.post("/api/extract", content=b"junk").status_code, 422)

    def test_write_requires_app_header(self):
        client = TestClient(app, base_url="http://localhost")
        self.assertEqual(client.put(self.path, json=self.document).status_code, 403)
        response = client.put(self.path, json=self.document,
                              headers={"X-Cilvette": "1", "If-Match": "0"})
        self.assertEqual(response.json()["revision"], 1)
        self.assertEqual(self.client.get(self.path).json()["document"]["name"], self.document["name"])

    def test_guard(self):
        response = self.client.post("/api/render", json=self.document,
                                    headers={"Origin": "https://example.org"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.post("/api/render", content=b"x"*256001).status_code, 413)
