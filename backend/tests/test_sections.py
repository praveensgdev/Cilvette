from io import BytesIO
from pathlib import Path
import unittest

import pdfplumber

from vitacraft.design import SectionStyle, TEMPLATES, TypeStyle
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
                    self.assertGreater(delta, 5)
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

    def test_skill_cells_follow_body_text_size(self):
        doc = example()
        doc.presentation.overrides.roles["text"] = TypeStyle(size=12)
        for size in (None, 9):
            if size:
                doc.presentation.sections["skills"] = SectionStyle(
                    roles={"text": TypeStyle(size=size)})
            with pdfplumber.open(BytesIO(render(doc))) as pdf:
                words = {w["text"]: w["size"] for w in
                         pdf.pages[-1].extract_words(extra_attrs=["size"])}
                self.assertAlmostEqual(words["Frameworks"], size or 12, delta=0.1)
                self.assertAlmostEqual(words["Django"], size or 12, delta=0.1)

    def test_education_fields_support_typography_overrides(self):
        doc = example()
        doc.presentation.sections["education"].roles = {
            "company": TypeStyle(weight="normal", style="italic"),
            "location": TypeStyle(weight="normal"),
            "date": TypeStyle(weight="normal"),
            "grade": TypeStyle(weight="normal", style="italic"),
        }
        with pdfplumber.open(BytesIO(render(doc))) as pdf:
            words = {w["text"]: w["fontname"] for w in
                     pdf.pages[-1].extract_words(extra_attrs=["fontname"])}
            self.assertIn("Bold", words["Bachelor"])
            self.assertIn("Italic", words["Lakeview"])
            self.assertIn("Italic", words["GPA"])
            for word in ("Ottawa", "2019", "Lakeview", "GPA"):
                self.assertNotIn("Bold", words[word])

    def test_grade_stays_with_institution_for_saved_layouts(self):
        doc = example()
        doc.presentation.sections["education"] = SectionStyle(
            educationLayout="grade-column", roles={"grade": TypeStyle(align="right", size=9), "company": TypeStyle(size=11),
                   "location": TypeStyle(size=8)})
        for template in TEMPLATES:
            doc.presentation.template = template
            with pdfplumber.open(BytesIO(render(doc))) as pdf:
                words = {w["text"]: w for w in pdf.pages[-1].extract_words(extra_attrs=["fontname", "size"])}
                self.assertAlmostEqual(words["GPA"]["top"], words["Ottawa"]["top"], delta=1)
                self.assertAlmostEqual(words["Bachelor"]["top"], words["2019"]["top"], delta=1)
                self.assertGreater(words["GPA"]["top"], words["2019"]["top"])
                self.assertNotIn("Bold", words["GPA"]["fontname"])
                for word in ("North", "Ottawa", "GPA"):
                    self.assertAlmostEqual(words[word]["size"], 11, delta=0.1)

    def test_classic_experience_header(self):
        doc = example()
        job = doc.content.sections[1].entries[0]
        job.title = "Staff Engineer"
        job.company = "Example Company"
        job.location = "Bengaluru"
        job.dates = "2021–Present"
        doc.presentation.overrides.roles.update(
            company=TypeStyle(size=11), location=TypeStyle(size=9))
        for template in ("classic-professional", "technical", "modern-minimal"):
            doc.presentation.template = template
            with pdfplumber.open(BytesIO(render(doc))) as pdf:
                page = pdf.pages[0]
                words = {w["text"]: w for w in page.extract_words(extra_attrs=["fontname", "size"])}
                title, company = words["Staff"], words["Example"]
                if template == "classic-professional":
                    date, location = words["2021–Present"], words["Bengaluru"]
                    self.assertAlmostEqual(title["top"], date["top"], delta=2)
                    self.assertGreater(date["x1"], page.width * 0.9)
                    self.assertGreater(company["top"], title["top"] + 5)
                    self.assertAlmostEqual(company["x0"], title["x0"], delta=1)
                    self.assertAlmostEqual(company["top"], location["top"], delta=1)
                    self.assertAlmostEqual(company["size"], 11, delta=0.1)
                    self.assertAlmostEqual(location["size"], company["size"], delta=0.1)
                    for word in (company, location):
                        self.assertIn("Italic", word["fontname"])
                        self.assertNotIn("Bold", word["fontname"])
                else:
                    self.assertAlmostEqual(title["top"], company["top"], delta=1)

    def test_classic_dates_share_typography(self):
        doc = example()
        job = doc.content.sections[1].entries[0]
        job.company = "Example Company"
        job.dates = "2022"
        with pdfplumber.open(BytesIO(render(doc))) as pdf:
            page = pdf.pages[-1]
            dates = {year: [w for w in page.extract_words(
                extra_attrs=["fontname", "size", "non_stroking_color"]
            ) if w["text"] == year][0] for year in ("2022", "2019")}
            experience, education = dates.values()
            for field in ("fontname", "non_stroking_color"):
                self.assertEqual(experience[field], education[field])
            for field in ("size", "x1"):
                self.assertAlmostEqual(experience[field], education[field], delta=0.1)
            self.assertAlmostEqual(education["size"], 10, delta=0.1)
            self.assertNotIn("Bold", education["fontname"])
