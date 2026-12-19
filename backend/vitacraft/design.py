"""Trusted print packages, bounded style properties and private font assets."""
import hashlib
import json
import os
import re
from io import BytesIO
from pathlib import Path
from typing import Annotated, Literal

from fontTools.ttLib import TTFont
from pydantic import BaseModel, ConfigDict, Field, model_validator
from weasyprint.urls import URLFetcherResponse

ROOT = Path(__file__).parent / "templates"
FONTS = ["Liberation Sans", "Source Sans 3", "Carlito", "Inter", "Liberation Serif",
         "Latin Modern Roman", "Lato", "Open Sans"]
COLOR = Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
Role = Literal["name", "title", "contact", "heading", "entry", "date", "text", "company", "location", "grade"]
SELECTORS = {"name": "h1", "title": ".role", "contact": ".contact", "heading": "h2",
             "entry": ":is(h3,.degree-title)", "company": ".company", "location": ".location", "grade": ".grade", "date": ".date", "text": ":is(p:not(.role,.contact),li,.skills th,.skills td)"}


def packages():
    result = {}
    for path in sorted(ROOT.glob("*/manifest.json")):
        manifest = json.loads(path.read_text())
        key = manifest["id"]
        if (key != path.parent.name or not re.fullmatch("[a-z0-9-]+", key)
                or manifest["contract"] != 1 or manifest["version"] != 1):
            raise ValueError(f"Invalid template package {key}")
        for name in ("resume.html.j2", "print.css"):
            if not (path.parent / name).is_file():
                raise ValueError(f"Missing {name} for {key}")
        result[key] = manifest
    return result


TEMPLATES = packages()


def font_root():
    return Path(os.getenv("VITACRAFT_DATA", "data")) / "fonts"


def inspect_font(data):
    if data[:4] not in (b"OTTO", b"\x00\x01\x00\x00"):
        raise ValueError
    with TTFont(BytesIO(data), lazy=False) as font:
        flags = font["OS/2"].fsType
        if flags & 0x0302 or "fvar" in font or "SVG " in font:
            raise ValueError
        if not all(ord(letter) in font.getBestCmap() for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"):
            raise ValueError
        font.ensureDecompiled()
        return {"label": font["name"].getDebugName(4), "weight": font["OS/2"].usWeightClass,
                "italic": bool(font["OS/2"].fsSelection & 1)}


def catalog():
    fonts = [{"id": name, "label": name} for name in FONTS]
    for path in sorted(font_root().glob("*.json")):
        if re.fullmatch(r"vc-[a-f0-9]{64}", path.stem) and path.with_suffix(".font").is_file():
            fonts.append({"id": path.stem, **json.loads(path.read_text())})
    return fonts


def font_resources(names):
    assets = {}
    rules = []
    for name in sorted(set(names) - set(FONTS)):
        data = (font_root() / f"{name}.font").read_bytes()
        if name != "vc-" + hashlib.sha256(data).hexdigest():
            raise ValueError("Font checksum mismatch")
        url = f"vitacraft://font/{name}"
        assets[url] = data
        rules.append(f'@font-face {{font-family:"{name}";src:url("{url}");}}')

    def fetch(url):
        if url not in assets:
            raise ValueError("External resources disabled")
        return URLFetcherResponse(url, assets[url], {}, 200)

    return "\n".join(rules), fetch


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_max_length=4000, allow_inf_nan=False)


class TypeStyle(Model):
    size: float | None = Field(None, ge=7, le=48)
    weight: Literal["normal", "bold"] | None = None
    style: Literal["normal", "italic"] | None = None
    textTransform: Literal["none", "uppercase", "lowercase", "capitalize"] | None = None
    letterSpacing: float | None = Field(None, ge=0, le=3.9)
    align: Literal["left", "center", "right", "justify"] | None = None
    color: COLOR | None = None
    font: str | None = None


class Style(Model):
    color: COLOR | None = None
    body: float | None = Field(None, ge=8, le=18)
    roles: dict[Role, TypeStyle] = {}


class SectionStyle(Style):
    educationLayout: Literal["inline", "stacked", "institution", "grade-column"] | None = None
    skillAlign: Literal["left", "right"] | None = None


class Layout(Style):
    leading: float | None = Field(None, ge=1, le=2)
    margin: float | None = Field(None, ge=8, le=35)
    gap: float | None = Field(None, ge=0, le=40)
    entryGap: float | None = Field(None, ge=0, le=40, exclude_if=lambda value: value is None)
    paragraph: float | None = Field(None, ge=0, le=24)
    divider: COLOR | None = None
    thickness: float | None = Field(None, ge=0, le=4)
    bullet: Literal["disc", "circle", "square", "none"] | None = None
    indent: float | None = Field(None, ge=8, le=48)


# Accept only complete, simple rules. No CSS functions, escapes, comments or URLs.
RULE = re.compile(
    r"(?:h1|h2|h3|p|li|\.role|\.date|\.contact)\s*\{\s*"
    r"(?:(?:letter-spacing\s*:\s*[0-3](?:\.\d)?pt|text-transform\s*:\s*(?:uppercase|none|capitalize)|"
    r"text-decoration\s*:\s*(?:underline|none))\s*;\s*)+\}\s*"
)


class Presentation(Model):
    template: str = "classic-professional"
    version: Literal[1] = 1
    density: Literal["compact", "standard", "spacious"] = "standard"
    font: str = "Liberation Sans"
    fallback: str = "Liberation Sans"
    overrides: Layout = Layout()
    sections: dict[str, SectionStyle] = {}
    css: str = Field("", max_length=1200)

    def families(self):
        return {self.font, self.fallback} | {
            role.font for style in [self.overrides, *self.sections.values()]
            for role in style.roles.values() if role.font
        }

    @model_validator(mode="after")
    def registered(self):
        if self.template not in TEMPLATES:
            raise ValueError("Unknown template")
        if self.families() - {item["id"] for item in catalog()}:
            raise ValueError("Unregistered font")
        source = self.css.strip()
        offset = 0
        while offset < len(source):
            match = RULE.match(source, offset)
            if not match:
                raise ValueError("Unsupported CSS rule")
            offset = match.end()
        return self


class Paper(Model):
    pageSize: Literal["A4", "Letter"] = "A4"


def style_rules(design):
    rules = []
    layout = design.overrides
    for selector, prop, value, unit in [
        ("body", "--entry-gap", layout.entryGap, "pt"),
        ("section p, li", "margin-bottom", layout.paragraph, "pt"),
        ("h2", "border-bottom-color", layout.divider, ""),
        ("h2", "border-bottom-width", layout.thickness, "pt"),
        ("ul", "list-style-type", layout.bullet, ""),
        ("ul", "padding-left", layout.indent, "pt"),
    ]:
        if value is not None:
            rules.append(f"{selector} {{{prop}:{value}{unit}}}")
    for prefix, style in [("", layout), *((f'#s-{key} ', item) for key, item in design.sections.items())]:
        for role, tokens in style.roles.items():
            properties = {
                "color": tokens.color, "text-align": tokens.align, "font-weight": tokens.weight,
                "font-style": tokens.style, "font-size": f"{tokens.size}pt" if tokens.size else None,
                "font-family": f'"{tokens.font}", "{design.fallback}"' if tokens.font else None,
                "text-transform": tokens.textTransform,
                "letter-spacing": f"{tokens.letterSpacing}pt" if tokens.letterSpacing is not None else None,
            }
            if tokens.size:
                if role == "company":
                    rules.append(f"{prefix}.education-details {{font-size:{tokens.size}pt}}")
                elif role == "location":
                    rules.append(f"{prefix}.education-details .location {{font-size:inherit}}")
                elif role == "grade":
                    rules.append(f"{prefix}.education-details .grade {{font-size:inherit}}")
            declarations = ";".join(f"{key}:{value}" for key, value in properties.items() if value)
            rules.append(f"{prefix}{SELECTORS[role]} {{{declarations}}}")
    return "\n".join([*rules, design.css])
