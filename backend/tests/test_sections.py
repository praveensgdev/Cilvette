from io import BytesIO
from pathlib import Path
import unittest

import pdfplumber

from vitacraft.design import SectionStyle, TEMPLATES, TypeStyle
from vitacraft.render import Entry, Resume, Section, load, render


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
    def test_technical_profile_experience_layout_and_spacing(self):
        doc = example()
        job = Entry(
            id="job", title="Engineer", company="Fieldwork", dates="2022–2024",
            location="Kelowna", highlights=["Recorded observations", "Published findings"],
        )
        job_without_metadata = Entry(
            id="legacy", title="Consultant", company=" ", location=" ",
            highlights=["Reviewed datasets"],
        )
        doc.content.sections[0].text = "Designs accessible services."
        doc.content.sections[1].entries = [job, job_without_metadata]

        def positions(template):
            doc.presentation.template = template
            with pdfplumber.open(BytesIO(render(doc))) as pdf:
                return {word["text"]: word for word in pdf.pages[0].extract_words()}

        technical = positions("technical")
        profile = positions("technical-profile")
        role, company = profile["Engineer"], profile["Fieldwork"]
        date, location = profile["2022–2024"], profile["Kelowna"]
        self.assertAlmostEqual(role["bottom"], date["bottom"], delta=2)
        self.assertAlmostEqual(company["bottom"], location["bottom"], delta=1)
        self.assertAlmostEqual(role["x0"], company["x0"], delta=0.1)
        self.assertAlmostEqual(date["x1"], location["x1"], delta=0.1)
        self.assertGreater(date["x0"], role["x1"])
        self.assertGreater(company["top"], role["bottom"])
        self.assertAlmostEqual(technical["Engineer"]["top"], technical["Fieldwork"]["top"], delta=0.1)

        job_without_metadata.company = job_without_metadata.location = ""
        without_metadata = positions("technical-profile")
        self.assertAlmostEqual(profile["Reviewed"]["top"], without_metadata["Reviewed"]["top"], delta=0.1)
        self.assertLess(profile["Published"]["top"] - profile["Recorded"]["top"],
                        technical["Published"]["top"] - technical["Recorded"]["top"])
        self.assertGreater(profile["EXPERIENCE"]["top"] - profile["services."]["bottom"],
                           technical["EXPERIENCE"]["top"] - technical["services."]["bottom"])

    def test_entry_gap_applies_to_jobs_projects_and_degrees(self):
        doc = example()
        doc.content.sections = [
            Section(
                id=kind, kind=kind, title=heading,
                entries=[
                    Entry(id=f"{kind}-{i}", title=f"{title}{i}", company="Example")
                    for i in (1, 2)
                ],
            )
            for kind, heading, title in (
                ("work", "Experience", "Engineer"),
                ("projects", "Projects", "Fieldnotes"),
                ("education", "Education", "Degree"),
            )
        ]
        for template in TEMPLATES:
            with self.subTest(template=template):
                doc.presentation.template = template
                gaps = {}
                for entry_gap in (None, 0, 4.5):
                    doc.presentation.overrides.entryGap = entry_gap
                    restored = Resume.model_validate_json(doc.model_dump_json())
                    with pdfplumber.open(BytesIO(render(restored))) as pdf:
                        tops = {word["text"].lower(): word["top"]
                                for word in pdf.pages[0].extract_words()}
                    gaps[entry_gap] = [
                        tops[second] - tops[first]
                        for first, second in (
                            ("engineer1", "engineer2"),
                            ("fieldnotes1", "fieldnotes2"),
                            ("degree1", "degree2"),
                            ("engineer2", "projects"),
                        )
                    ]
                default = 11 if template == "modern-minimal" else 8
                for i, expected in enumerate((default, default, 3, 0)):
                    self.assertAlmostEqual(gaps[None][i] - gaps[0][i], expected, delta=0.1)
                for i, expected in enumerate((4.5, 4.5, 4.5, 0)):
                    self.assertAlmostEqual(gaps[4.5][i] - gaps[0][i], expected, delta=0.1)

    def test_project_details_spacing_and_legacy_fields(self):
        doc = example()
        doc.content.sections = [
            Section(id="projects", kind="projects", title="Projects", entries=[
                Entry(id="project", title="Fieldnotes", company="Independent",
                      highlights=["Catalogued field observations"]),
            ]),
        ]
        entry = doc.content.sections[0].entries[0]
        doc.presentation.sections.clear()
        for template in TEMPLATES:
            doc.presentation.template = template
            gaps = []
            for description in ("", "   ", "Mapping and photography"):
                with self.subTest(template=template, description=description):
                    entry.description = description
                    restored = Resume.model_validate_json(doc.model_dump_json())
                    with pdfplumber.open(BytesIO(render(restored))) as pdf:
                        words = {word["text"]: word for word in pdf.pages[0].extract_words()}
                    self.assertAlmostEqual(words["Fieldnotes"]["top"], words["Independent"]["top"], delta=1)
                    gaps.append(words["Catalogued"]["top"] - words["Fieldnotes"]["top"])
                    if description.strip():
                        self.assertGreater(words["Mapping"]["top"], words["Fieldnotes"]["bottom"])
                        self.assertGreater(words["Catalogued"]["top"] - words["Mapping"]["bottom"], 3)
                    else:
                        self.assertNotIn("Mapping", words)
            self.assertAlmostEqual(gaps[0], gaps[1], delta=0.1)
            self.assertGreater(gaps[2], gaps[0])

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
                    if template == "navy-sidebar":
                        self.assertAlmostEqual(words["2021"]["x0"], words["Master"]["x0"], delta=0.5)
                        self.assertAlmostEqual(words["2019"]["x0"], words["Bachelor"]["x0"], delta=0.5)
                        self.assertLess(words["Master"]["x0"], words["Sofía"]["x0"])
                        self.assertAlmostEqual(words["Master"]["x0"], words["Languages"]["x0"], delta=0.5)
                    else:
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
                if template == "navy-sidebar":
                    self.assertAlmostEqual(words["GPA"]["top"], words["Ottawa"]["top"], delta=15)
                    self.assertGreater(words["2019"]["top"], words["Bachelor"]["top"])
                else:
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
        with pdfplumber.open(BytesIO(render(doc))) as pdf:
            words = {w["text"]: w for w in pdf.pages[0].extract_words(extra_attrs=["fontname", "size"])}
            title, company = words["Staff"], words["Example"]
            date, location = words["2021–Present"], words["Bengaluru"]
            self.assertAlmostEqual(title["top"], company["top"], delta=1)
            self.assertGreater(company["x0"], title["x1"])
            self.assertGreater(date["top"], title["bottom"])
            self.assertAlmostEqual(date["x0"], title["x0"], delta=1)
            self.assertAlmostEqual(date["bottom"], location["bottom"], delta=1)
            self.assertAlmostEqual(date["size"], 10, delta=0.1)
            self.assertAlmostEqual(location["size"], 9, delta=0.1)
            self.assertIn("Bold", company["fontname"])

    def test_classic_education_keeps_shared_date_layout(self):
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
            self.assertLess(experience["x1"], page.width * 0.25)
            self.assertGreater(education["x1"], page.width * 0.9)
            self.assertNotIn("Bold", experience["fontname"])
            self.assertIn("Bold", education["fontname"])

    def test_navy_sidebar_keeps_columns_and_content_on_continuation_pages(self):
        doc = example()
        doc.presentation.template = "navy-sidebar"
        work = doc.content.sections[1]
        skills = doc.content.sections[-1]
        work.entries = [
            Entry(id=f"job-{i}", title=f"Role{i:02}", company="Example Studio", dates="2020–2021")
            for i in range(30)
        ]
        skills.text = "\n".join(
            f"Skill{i:02} — Evaluation and design tools" for i in range(40)
        )
        doc.content.sections[0].hidden = True
        with pdfplumber.open(BytesIO(render(doc))) as pdf:
            pages = [page.extract_words() for page in pdf.pages]
            first = {word["text"]: word for word in pages[0]}
            self.assertLess(first["CONTACT"]["x0"], first["Sofía"]["x0"])
            self.assertEqual(
                {link["uri"] for link in pdf.pages[0].hyperlinks},
                {"mailto:sofia@example.com", "https://example.com/work"},
            )
            self.assertGreater(len(pages), 1)
            for prefix, count in (("Role", 30), ("Skill", 40)):
                matches = [
                    word for page in pages for word in page
                    if word["text"].startswith(prefix) and word["text"][len(prefix):].isdigit()
                ]
                self.assertEqual([word["text"] for word in matches],
                                 [f"{prefix}{i:02}" for i in range(count)])
                self.assertTrue(any(word in pages[1] for word in matches))
                for word in matches:
                    self.assertAlmostEqual(word["x0"], first[f"{prefix}00"]["x0"], delta=0.5)
            for page in pages:
                self.assertNotIn("PROFILE", {word["text"] for word in page})
            for page in pdf.pages:
                self.assertTrue(all(0 <= char["top"] <= char["bottom"] <= page.height
                                    for char in page.chars))
                image = page.to_image(resolution=48).original
                self.assertEqual(image.getpixel((round(image.width * 0.05), image.height // 2)),
                                 (27, 50, 77))
