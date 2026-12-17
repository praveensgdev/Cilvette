import argparse
import json
import re
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from markupsafe import Markup
from pydantic import BaseModel, ConfigDict, Field, model_validator
from weasyprint import HTML

PACKAGE = Path(__file__).parent / "templates" / "classic-professional"
MANIFEST = json.loads((PACKAGE / "manifest.json").read_text())
FONTS = ["Liberation Sans", "Source Sans 3", "Carlito", "Inter", "Liberation Serif"]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_max_length=4000)


class Basics(Model):
    name: str = Field(max_length=150)
    label: str
    contact: str


class Entry(Model):
    id: str
    title: str
    dates: str = ""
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


class Style(Model):
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    body: float | None = Field(default=None, ge=8, le=18)


class Presentation(Model):
    template: Literal["classic-professional"] = "classic-professional"
    version: Literal[1] = 1
    density: Literal["compact", "standard", "spacious"] = "standard"
    font: str = "Liberation Sans"
    overrides: Style = Style()
    sections: dict[str, Style] = {}


class Paper(Model):
    pageSize: Literal["A4", "Letter"] = "A4"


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
        if self.presentation.font not in FONTS:
            raise ValueError("Unregistered font")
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
env = Environment(loader=FileSystemLoader(PACKAGE), autoescape=True, undefined=StrictUndefined)
env.filters["md"] = lambda source: Markup(markdown.renderInline(source))


def deny_fetch(url, **kwargs):
    raise ValueError("External resources disabled")


def render(document):
    design = document.presentation
    base = MANIFEST["defaults"] | MANIFEST["density"][design.density]
    base.update(design.overrides.model_dump(exclude_none=True))
    styles = {
        section.id: base | design.sections.get(section.id, Style()).model_dump(exclude_none=True)
        for section in document.content.sections
    }
    markup = env.get_template("resume.html.j2").render(
        doc=document, base=base, styles=styles, css=(PACKAGE / "print.css").read_text()
    )
    return HTML(string=markup, url_fetcher=deny_fetch).write_pdf()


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
