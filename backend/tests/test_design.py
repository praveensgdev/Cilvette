import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pdfplumber
from fastapi.testclient import TestClient
from pydantic import ValidationError

from vitacraft.api import app
from vitacraft.design import Presentation, TEMPLATES, TypeStyle
from vitacraft.render import load, render


class DesignTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        settings = patch.dict(os.environ, VITACRAFT_DATA=directory.name)
        settings.start()
        self.addCleanup(settings.stop)
        self.client = TestClient(app, base_url="http://localhost", headers={"X-VitaCraft": "1"})
        self.resume = load(Path("tests/fixtures/short.json"))

    def test_packages(self):
        original = self.resume.content.model_dump_json()
        fingerprints = set()
        for key in TEMPLATES:
            for density in ("standard", "compact", "spacious"):
                for size in ("A4", "Letter"):
                    with self.subTest(key=key, density=density, size=size):
                        self.resume.presentation = Presentation(template=key, density=density)
                        self.resume.pdf.pageSize = size
                        with pdfplumber.open(io.BytesIO(render(self.resume))) as pdf:
                            self.assertAlmostEqual(pdf.pages[0].width, 612 if size == "Letter" else 595.28, delta=.1)
                            skills_pages = pdf.pages
                            if key == "navy-sidebar":
                                margin = TEMPLATES[key]["density"][density]["margin"] * 72 / 25.4
                                skills_pages = [
                                    page.crop((0, 0, margin + 0.32 * (page.width - 2 * margin), page.height))
                                    for page in pdf.pages
                                ]
                            text = " ".join(page.extract_text() for page in skills_pages)
                            self.assertIn("accessibility audits", " ".join(text.split()))
                            if density == "standard" and size == "A4":
                                fingerprints.add(pdf.pages[0].to_image(resolution=48).original.tobytes())
                        self.assertEqual(self.resume.content.model_dump_json(), original)
        self.assertEqual(len(fingerprints), len(TEMPLATES))

    def test_safe_styles(self):
        for css in ["@import 'x';", "p {color:url(file:///x);}", "</style>", "h2 { letter-spacing: 900pt; }"]:
            with self.assertRaises(ValidationError):
                Presentation(css=css)
        for fields in ({"letterSpacing": -0.1}, {"letterSpacing": 4}, {"textTransform": "invalid"}):
            with self.assertRaises(ValidationError):
                Presentation(overrides={"roles": {"heading": fields}})
        self.resume.presentation = Presentation(
            css="h2 { text-transform: uppercase; }",
            overrides={"roles": {"heading": {"size": 14}}},
            sections={"profile": {"roles": {"heading": {"size": 16, "color": "#aa3322"}}}})
        with pdfplumber.open(io.BytesIO(render(self.resume))) as pdf:
            words = pdf.pages[0].extract_words(extra_attrs=["size"])
            sizes = {word["text"]: round(word["size"]) for word in words}
            self.assertEqual(sizes["PROFILE"], 16)
            self.assertEqual(sizes["EXPERIENCE"], 14)

    def test_text_case_and_letter_spacing_reset(self):
        self.resume.content.sections[0].title = "Overview"
        self.resume.content.sections[1].title = "Employment"
        original = self.resume.content.model_dump_json()
        self.resume.presentation = Presentation(
            template="technical",
            overrides={"roles": {"heading": {"textTransform": "none", "letterSpacing": 0}}},
            sections={"profile": {"roles": {"heading": {"textTransform": "lowercase", "letterSpacing": 2}}}},
        )

        def headings():
            with pdfplumber.open(io.BytesIO(render(self.resume))) as pdf:
                return {word["text"]: word["x1"] - word["x0"] for word in pdf.pages[0].extract_words()
                        if word["text"].lower() in {"overview", "employment"}}

        scoped = headings()
        self.assertEqual(scoped.keys(), {"overview", "Employment"})
        self.resume.presentation.sections.clear()
        inherited = headings()
        self.assertEqual(inherited.keys(), {"Overview", "Employment"})
        self.assertEqual(scoped["Employment"], inherited["Employment"])
        self.resume.presentation.overrides.roles.clear()
        reset = headings()
        self.assertEqual(reset.keys(), {"OVERVIEW", "EMPLOYMENT"})

        self.resume.presentation.overrides.roles["heading"] = TypeStyle(textTransform="lowercase", letterSpacing=0)
        unspaced = headings()
        self.assertGreater(scoped["overview"], unspaced["overview"] + 5)
        self.resume.presentation.overrides.roles["heading"] = TypeStyle(letterSpacing=0)
        self.assertGreater(reset["OVERVIEW"], headings()["OVERVIEW"] + 3)
        self.assertEqual(self.resume.content.model_dump_json(), original)

    def test_preset(self):
        payload = {"name": "Engineering", "presentation": {"template": "technical"}, "pdf": {"pageSize": "Letter"}}
        self.assertEqual(self.client.post("/api/presets", json=payload).status_code, 200)
        self.assertEqual(self.client.post("/api/presets", json=payload).status_code, 409)
        saved = self.client.get("/api/design").json()["presets"][0]
        self.assertEqual(saved["presentation"]["template"], "technical")
        self.assertEqual(saved["pdf"], payload["pdf"])

    def test_uploaded_font(self):
        self.assertEqual(self.client.post("/api/fonts", content=b"invalid").status_code, 422)
        data = Path("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf").read_bytes()
        upload = self.client.post("/api/fonts", content=data)
        self.assertEqual(upload.status_code, 200, upload.text)
        self.resume.presentation = Presentation(font=upload.json()["id"])
        with pdfplumber.open(io.BytesIO(render(self.resume))) as pdf:
            chars = pdf.pages[0].chars
            self.assertIn(upload.json()["id"], chars[0]["fontname"])
            # "Sofía Müller" includes narrow and wide glyphs in a proportional face.
            self.assertEqual(len({round(c["adv"], 2) for c in chars[:12]}), 1)
