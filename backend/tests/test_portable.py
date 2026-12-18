import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from weasyprint import HTML

from vitacraft.api import app
from vitacraft.portable import import_result, parse
from vitacraft.render import load, render, Resume


class Portability(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        env = patch.dict(os.environ, VITACRAFT_DATA=directory.name)
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app, base_url="http://localhost", headers={"X-VitaCraft": "1"})
        self.doc = load(Path("tests/fixtures/short.json"))

    def test_native(self):
        raw = self.doc.model_dump()
        raw["content"]["sections"][0]["hidden"] = True
        raw["presentation"].update(template="technical", font="Inter", density="compact",
                                   sections={"profile":{"roles":{"heading":{"size":15}}}})
        raw["pdf"]["pageSize"] = "Letter"
        raw["content"]["basics"]["contact"] = "2025-01-02\nYes · José"
        for kind in ("json", "yaml"):
            file = self.client.post("/api/export/" + kind, json=raw)
            self.assertEqual(file.status_code, 200)
            result = self.client.post("/api/import/" + kind, content=file.content)
            self.assertEqual(result.status_code, 200, result.text[:100])
            self.assertEqual(Resume.model_validate(result.json()["document"]), Resume.model_validate(raw))
        self.assertEqual(self.client.get("/api/resumes").json(), [])

    def test_rejection(self):
        for kind, data in [
            ("json", b'{"schemaVersion":2}'), ("json", b'{"basics":{},"basics":{}}'),
            ("yaml", b"basics: &a [*a]"), ("yaml", b"basics: !!python/object:foo {}"),
            ("yaml", b"basics: {}\nbasics: {}"), ("yaml", b"[" * 40 + b"]" * 40),
            ("md", b"### orphan"), ("pdf", b"wrong signature"),
        ]:
            with self.subTest(kind=kind, data=data):
                self.assertIn("error", import_result(data, kind))

    def test_missing_font(self):
        raw = self.doc.model_dump()
        raw["presentation"]["font"] = "vc-" + "a"*64
        result = parse(json.dumps(raw).encode(), "json")
        self.assertIn("unavailable", result["warnings"][0])
        self.assertEqual(result["document"]["presentation"]["font"], "Liberation Sans")

    def test_markdown(self):
        data = b"# Alex\nDesigner\ncontact@example.com\n## Work experience\n### Lead\n* One\n- Two"
        doc = parse(data, "md")["document"]
        self.assertEqual(doc["content"]["sections"][0]["entries"][0]["highlights"], ["One","Two"])
        self.assertEqual(doc["content"]["sections"][0]["kind"], "work")
        doc["content"]["sections"][0]["hidden"] = True
        exported = self.client.post("/api/export/md", json=doc)
        self.assertNotIn("Lead", exported.text)

    def test_json_resume(self):
        data = {"basics":{"name":"Alex", "summary":"Researcher"},
                "work":[{"name":"Lab","position":"Lead","startDate":"2020","highlights":["Published"]}],
                "skills":[{"name":"Data","keywords":["Python","SQL"]}], "extension":{}}
        result = parse(json.dumps(data).encode(), "json")
        sections = result["document"]["content"]["sections"]
        self.assertEqual(sections[1]["entries"][0]["company"], "Lab")
        self.assertEqual(sections[2]["entries"][0]["description"], "Python, SQL")
        self.assertTrue(any("extension" in note for note in result["warnings"]))

    def test_pdf(self):
        result = parse(render(self.doc), "pdf")
        mapped = result["document"]["content"]
        self.assertEqual(mapped["basics"]["name"], "Sofía Müller")
        self.assertEqual([s["kind"] for s in mapped["sections"]],
                         ["summary","work","projects","education","skills"])
        self.assertIn("Northline", mapped["sections"][1]["entries"][0]["title"])
        self.assertIn("https://example.com/atlas", result["source"])

    def test_columns(self):
        data = HTML(string="""<style>div {width:46%;float:left}</style>
            <div>Skills<br>Customer research<br>Service design<br>Data analysis</div>
            <div>Education<br>University of Example<br>Product Design<br>Class of 2019</div>""").write_pdf()
        result = parse(data, "pdf")
        self.assertLess(result["source"].index("Data analysis"), result["source"].index("Education"))
        self.assertEqual([s["kind"] for s in result["document"]["content"]["sections"]], ["skills","education"])

    def test_review_and_confirm(self):
        pdf = render(self.doc)
        result = self.client.post("/api/import/pdf", content=pdf)
        self.assertEqual(result.status_code, 200, result.text[:100])
        self.assertEqual(self.client.get("/api/resumes").json(), [])
        draft = result.json()["document"]
        draft["presentation"]["template"] = "modern-minimal"
        draft["content"]["basics"]["name"] = "Corrected Name"
        key = "/api/resumes/bd45363c-1eef-44c6-8374-6447a29813ae"
        for _ in range(2):
            self.assertEqual(self.client.put(key, json=draft, headers={"If-Match":"0"}).status_code, 200)
        self.assertEqual(len(self.client.get("/api/resumes").json()), 1)
        self.assertEqual(self.client.get(key).json()["document"], draft)

    def test_complex_pdf(self):
        long = load(Path("tests/fixtures/long.json"))
        result = parse(render(long), "pdf")
        self.assertIn("accessibility audits", " ".join(result["source"].split()))
        self.assertTrue(any(s["kind"] == "education" for s in result["document"]["content"]["sections"]))
        self.assertIn("error", import_result(HTML(string="<p></p>").write_pdf(), "pdf"))
