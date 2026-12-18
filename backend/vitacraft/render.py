import argparse
import json
import re
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from markupsafe import Markup
from pydantic import Field, model_validator
from weasyprint import HTML

from .design import (FONTS, ROOT, TEMPLATES, Model, Paper, Presentation, Style,
                     font_resources, style_rules)

MANIFEST = TEMPLATES["classic-professional"]


class Basics(Model):
    name: str = Field(max_length=150)
    label: str
    contact: str


class Entry(Model):
    id: str
    title: str
    company: str = ""
    location: str = ""
    dates: str = ""
    grade: str = ""
    description: str = ""
    highlights: list[str] = Field(default_factory=list, max_length=60)


class Section(Model):
    hidden: bool = False
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    kind: Literal["summary", "work", "education", "skills", "projects", "custom"]
    title: str
    text: str = Field(default="", max_length=40000)
    entries: list[Entry] = Field(default_factory=list, max_length=50)


class Content(Model):
    basics: Basics
    sections: list[Section] = Field(max_length=24)


class Resume(Model):
    schemaVersion: Literal[1]
    name: str
    content: Content
    presentation: Presentation = Presentation()
    pdf: Paper = Paper()

    @model_validator(mode="after")
    def references(self):
        ids = [section.id for section in self.content.sections]
        entries = [entry.id for section in self.content.sections for entry in section.entries]
        if len(set(ids)) != len(ids) or len(set(entries)) != len(entries):
            raise ValueError("Duplicate IDs")
        if self.presentation.sections.keys() - set(ids):
            raise ValueError("Unknown section")
        return self


markdown = MarkdownIt("commonmark", {"html": False}).disable(["image", "autolink"])


def safe_url(url):
    try:
        parsed = urlsplit(url)
        if parsed.scheme in ("https", "http"):
            return bool(parsed.hostname)
        return parsed.scheme in ("mailto", "tel") and bool(parsed.path)
    except ValueError:
        return False


markdown.validateLink = safe_url
env = Environment(loader=FileSystemLoader(ROOT), autoescape=True, undefined=StrictUndefined)
env.filters["md"] = lambda source: Markup(markdown.renderInline(source))


def skill_blocks(text):
    """Recognize two-column pipe rows, leaving other text as inline Markdown."""
    blocks = []
    for line in text.splitlines():
        row = line.strip()
        cells = re.split(r"(?<!\\)\|", row[1:-1]) if row.startswith("|") and row.endswith("|") else []
        if len(cells) != 2:
            if blocks and "plain" in blocks[-1]:
                blocks[-1]["plain"] += "\n" + line
            else:
                blocks.append({"plain": line})
            continue
        if not blocks or "rows" not in blocks[-1]:
            blocks.append({"rows": [], "align": "left"})
        block = blocks[-1]
        left, right = (cell.strip() for cell in cells)
        if len(block["rows"]) == 1 and all(re.fullmatch(r":?-{3,}:?", c) for c in (left, right)):
            block["align"] = "right" if right.endswith(":") else "left"
            block["header"] = block["rows"].pop()
        else:
            block["rows"].append((left, right))
    return blocks


env.filters["skill_blocks"] = skill_blocks


def deny_fetch(url, **kwargs):
    raise ValueError("External resources disabled")


def render(document):
    design = document.presentation
    manifest = TEMPLATES[design.template]
    base = manifest["defaults"] | manifest["density"][design.density]
    base.update(design.overrides.model_dump(exclude_none=True))
    styles = {
        section.id: base | design.sections.get(section.id, Style()).model_dump(exclude_none=True)
        for section in document.content.sections
    }
    faces, fetch = font_resources(design.families())
    css = "\n".join([faces, (ROOT / "base.css").read_text(),
                     (ROOT / design.template / "print.css").read_text(), style_rules(design)])
    markup = env.get_template(f"{design.template}/resume.html.j2").render(
        doc=document, base=base, styles=styles, css=css
    )
    return HTML(string=markup, url_fetcher=fetch).write_pdf()


def load(path):
    with path.open("rb") as stream:
        raw = stream.read(256001)
    if len(raw) > 256000:
        raise ValueError("Document exceeds 256 KB")
    return Resume.model_validate_json(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_bytes(render(load(args.input)))
