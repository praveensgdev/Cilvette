import base64
from io import BytesIO
from pathlib import Path
import unittest

from fastapi.testclient import TestClient
import pdfplumber
from weasyprint import HTML

from vitacraft.api import app
from vitacraft.reconstruct import reconstruct
from vitacraft.render import load, render


class LayoutTests(unittest.TestCase):
    def test_classic(self):
        original = render(load(Path("tests/fixtures/short.json")))
        client = TestClient(app, base_url="http://localhost", headers={"X-VitaCraft":"1"})
        response = client.post("/api/reconstruct", content=original)
        self.assertEqual(response.status_code, 200, response.text[:150])
        result = response.json()
        self.assertIn("Liberation Sans", result["faces"].values())
        with pdfplumber.open(BytesIO(original)) as before, pdfplumber.open(BytesIO(base64.b64decode(result["pdf"]))) as after:
            a, b = before.pages[0], after.pages[0]
            self.assertEqual(a.extract_text().split(), b.extract_text().split())
            self.assertEqual({x["uri"] for x in a.hyperlinks}, {x["uri"] for x in b.hyperlinks})
            self.assertEqual(len([r for r in b.rects if r["width"] > 500 and r["height"] < 1]), 5)
            self.assertAlmostEqual(a.width, b.width, delta=0.1)
            self.assertAlmostEqual(a.height, b.height, delta=0.1)
            for left, right in zip(a.extract_words(), b.extract_words(), strict=True):
                self.assertAlmostEqual(left["x0"], right["x0"], delta=2)
                self.assertAlmostEqual(left["top"], right["top"], delta=0.3)

    def test_substitution(self):
        data = HTML(string="""<style>@page{size:letter}p{font:12pt 'Liberation Mono'}</style>
            <p>First &amp; &lt;script&gt;</p><p style="break-before:page">Second</p>""").write_pdf()
        result = reconstruct(data, "Carlito")
        self.assertIn("Carlito", result["faces"].values())
        with pdfplumber.open(BytesIO(base64.b64decode(result["pdf"]))) as pdf:
            self.assertEqual(len(pdf.pages), 2)
            self.assertIn("<script>", pdf.pages[0].extract_text())
            self.assertEqual(pdf.pages[1].extract_text(), "Second")

    def test_invalid(self):
        client = TestClient(app, base_url="http://localhost", headers={"X-VitaCraft":"1"})
        for path, data in [("", b"broken"), ("", HTML(string="").write_pdf()),
                           ("?fallback=invalid", b"broken")]:
            self.assertEqual(client.post("/api/reconstruct" + path, content=data).status_code, 422)

    def test_link_filter_and_columns(self):
        data = HTML(string="""<style>div{position:absolute;top:20pt;line-height:2}</style>
            <div><a href="file:///private">Left</a><br>Skills<br>Projects</div>
            <div style="left:260pt"><a href="https://example.org/">Right</a><br>Education<br>Training</div>""").write_pdf()
        result = reconstruct(data, "Liberation Sans")
        self.assertTrue(any("unsafe" in w for w in result["warnings"]))
        with pdfplumber.open(BytesIO(base64.b64decode(result["pdf"]))) as pdf:
            page = pdf.pages[0]
            self.assertEqual([link["uri"] for link in page.hyperlinks], ["https://example.org/"])
            words = {w["text"]: w["x0"] for w in page.extract_words()}
            self.assertGreater(words["Right"] - words["Left"], 240)
