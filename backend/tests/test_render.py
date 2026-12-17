import io
import json
import unittest
from pathlib import Path

import pdfplumber
from pydantic import ValidationError
from pypdf import PdfReader

from vitacraft.extract import extract
from vitacraft.render import MANIFEST, Resume, deny_fetch, load, markdown, render
from vitacraft.samples import cases, inventory


class RenderingTests(unittest.TestCase):
    def setUp(self):
        self.doc = load(Path("tests/fixtures/short.json"))

    def test_validation(self):
        for field, value in [("font", "url(evil)"), ("density", "tiny"),
                             ("overrides", {"color": "red; background:url(x)"}),
                             ("sections", {"absent": {"body": 12}})]:
            raw = self.doc.model_dump()
            raw["presentation"][field] = value
            with self.assertRaises(ValidationError):
                Resume.model_validate(raw)
        self.doc.content.sections.append(self.doc.content.sections[0])
        with self.assertRaises(ValidationError):
            Resume.model_validate(self.doc.model_dump())

    def test_no_resources_or_active_markup(self):
        for url in ("file:///etc/passwd", "https://example.com", "data:text/plain,abc"):
            with self.assertRaises(ValueError):
                deny_fetch(url)
        html = markdown.renderInline('<script>x</script> ![x](https://example.com) [x](javascript:evil) [x](file:///etc/passwd)')
        for token in ("<script", "<img", 'href="javascript:', 'href="file:'):
            self.assertNotIn(token, html)

    def test_registry(self):
        expected = json.loads(Path("fonts/manifest.json").read_text())
        self.assertEqual({key: face["sha256"] for key, face in inventory().items()},
                         {key: face["sha256"] for key, face in expected.items()})

    def test_samples(self):
        for name, doc in cases():
            with self.subTest(name=name):
                data = render(doc)
                reader = PdfReader(io.BytesIO(data))
                self.assertEqual(len(reader.pages), 2 if name == "long" else 1)
                self.assertEqual(reader.metadata.title, doc.name)
                urls = set()
                for page in reader.pages:
                    self.assertAlmostEqual(float(page.mediabox.width), 612 if name == "letter" else 595.28, delta=.1)
                    for font in page["/Resources"]["/Font"].get_object().values():
                        descendant = font.get_object()["/DescendantFonts"][0].get_object()
                        descriptor = descendant["/FontDescriptor"]
                        self.assertTrue(any(key.startswith("/FontFile") and descriptor[key].get_data()
                                            for key in descriptor))
                    for annotation in page.get("/Annots", []):
                        urls.add(annotation.get_object()["/A"]["/URI"])
                self.assertEqual(urls, {"mailto:sofia@example.com", "https://example.com/work", "https://example.com/atlas"})
                with pdfplumber.open(io.BytesIO(data)) as pdf:
                    chars = [char for page in pdf.pages for char in page.chars]
                    fonts = {char["fontname"] for char in chars}
                    family = doc.presentation.font.replace(" ", "-")
                    self.assertTrue(all(family in font for font in fonts), fonts)
                    self.assertTrue(any("Bold" in font for font in fonts))
                    self.assertTrue(any("Italic" in font for font in fonts))
                    preset = MANIFEST["density"][doc.presentation.density]
                    self.assertAlmostEqual(chars[0]["size"], preset["name"], delta=.01)
                    self.assertIn(preset["body"], {round(c["size"], 2) for c in chars})
                    for page in pdf.pages:
                        self.assertTrue(all(0 <= c["x0"] <= c["x1"] <= page.width and
                                            0 <= c["top"] <= c["bottom"] <= page.height for c in page.chars))
                        self.assertNotIn(page.extract_text().splitlines()[-1],
                                         [s.title for s in doc.content.sections])

    def test_extraction_and_repeatability(self):
        for name in ("short", "long"):
            doc = load(Path(f"tests/fixtures/{name}.json"))
            data = render(doc)
            self.assertEqual(data, render(doc))
            result = extract(data)
            for library in ("pypdf", "pdfplumber"):
                text = " ".join(" ".join(result[library]).split())
                positions = [text.index(value) for value in ("Sofía Müller", "Profile", "Experience", "Neighbourhood Atlas", "Education", "Skills")]
                self.assertEqual(positions, sorted(positions))
                self.assertIn("accessibility audits", text)

    def test_style_precedence(self):
        raw = self.doc.model_dump()
        raw["presentation"].update(overrides={"body": 12}, sections={"profile": {"body": 10.5}})
        with pdfplumber.open(io.BytesIO(render(Resume.model_validate(raw)))) as pdf:
            words = pdf.pages[0].extract_words(extra_attrs=["size"])
            sizes = {word["text"]: round(word["size"], 1) for word in words}
            self.assertEqual(sizes["researchers"], 10.5)
            self.assertEqual(sizes["Redesigned"], 12)

    def test_long_entry_flows(self):
        self.doc.content.sections[1].entries[0].highlights = [
            f"Observation {i} with multiple lines of detailed accessibility testing notes. " * 3
            for i in range(40)
        ]
        pages = PdfReader(io.BytesIO(render(self.doc))).pages
        self.assertGreater(len(pages), 1)
        text = " ".join(page.extract_text() for page in pages)
        self.assertIn("Observation 39", text)
        self.assertIn("accessibility audits", text)

    def test_canonical_pages(self):
        import platform
        import tempfile
        from vitacraft.verify import fingerprints

        if platform.machine() != "aarch64":
            self.skipTest("Only Linux ARM64 page baselines have been measured")
        expected = json.loads(Path("tests/fixtures/linux-arm64.json").read_text())
        with tempfile.TemporaryDirectory() as directory:
            for name, doc in cases():
                with self.subTest(name=name):
                    path = Path(directory) / "sample.pdf"
                    path.write_bytes(render(doc))
                    self.assertEqual(fingerprints(path)["pages"], expected[name]["pages"])
