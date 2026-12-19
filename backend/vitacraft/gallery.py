"""Generate gallery artwork only from bundled synthetic fixtures."""
from io import BytesIO
from pathlib import Path

import pdfplumber

from .design import ROOT, TEMPLATES
from .render import load, render


if __name__ == "__main__":
    doc = load(Path("tests/fixtures/short.json"))
    for key in TEMPLATES:
        sample = load(Path("tests/fixtures/technical-profile.json")) if key == "technical-profile" else doc
        sample.presentation.template = key
        with pdfplumber.open(BytesIO(render(sample))) as pdf:
            pdf.pages[0].to_image(resolution=48, antialias=True).save(
                ROOT / key / "thumbnail.png")
