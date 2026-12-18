from io import BytesIO
from pathlib import Path
import unittest

import pdfplumber

from vitacraft.design import SectionStyle, TEMPLATES
from vitacraft.render import Entry, Resume, load, render


def example():
    doc = load(Path("tests/fixtures/short.json"))
    education, skills = doc.content.sections[-2:]
    education.entries = [
        Entry(id="master", title="Master of Computer Science", company="Lakeview University",
              location="Toronto", dates="2021"),
        Entry(id="bachelor", title="Bachelor of Engineering", company="North College",
              location="Ottawa", grade="GPA 3.8/4", dates="2019"),
    ]
    skills.text = "| Languages | **Python**, SQL |\n| Frameworks | [Django](https://example.org/) |"
    doc.presentation.sections = {"education": SectionStyle(educationLayout="inline")}
    return doc


class SectionTests(unittest.TestCase):
    def test_layouts(self):
        doc = example()
        for template in TEMPLATES:
            doc.presentation.template = template
            for layout in ("inline", "stacked", "institution"):
                doc.presentation.sections["education"].educationLayout = layout
                restored = Resume.model_validate_json(doc.model_dump_json())
                with self.subTest(template=template, layout=layout), pdfplumber.open(BytesIO(render(restored))) as pdf:
                    page = pdf.pages[-1]
                    words = {w["text"]: w for w in page.extract_words()}
                    self.assertAlmostEqual(words["2021"]["x1"], words["2019"]["x1"], delta=0.5)
                    self.assertGreater(words["2021"]["x0"], page.width * 0.8)
                    self.assertIn("GPA", words)
                    delta = words["Lakeview"]["top"] - words["Master"]["top"]
                    if layout == "inline":
                        self.assertAlmostEqual(delta, 0, delta=1)
                    elif layout == "stacked":
                        self.assertGreater(delta, 5)
                    else:
                        self.assertLess(delta, -5)
                    self.assertAlmostEqual(words["Python,"]["x0"], words["Django"]["x0"], delta=1)
                    self.assertIn("https://example.org/", [a["uri"] for a in page.hyperlinks])

    def test_markdown_alignment(self):
        doc = example()
        doc.content.sections[-1].text = "| Category | Tools |\n| --- | ---: |\n| Data | SQL |\n| UI | TypeScript |"
        for align in (None, "left"):
            doc.presentation.sections["skills"] = SectionStyle(skillAlign=align)
            with pdfplumber.open(BytesIO(render(doc))) as pdf:
                words = {w["text"]: w for w in pdf.pages[-1].extract_words()}
                edge = "x0" if align else "x1"
                self.assertAlmostEqual(words["SQL"][edge], words["TypeScript"][edge], delta=1)
