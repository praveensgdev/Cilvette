import hashlib
import json
from pathlib import Path

from fontTools.ttLib import TTFont

from .render import FONTS, load, render

OUTPUT = Path("/output")


def cases():
    short = load(Path("tests/fixtures/short.json"))
    for font in FONTS:
        sample = short.model_copy(deep=True)
        sample.presentation.font = font
        yield font.lower().replace(" ", "-"), sample
    for density in ("compact", "spacious"):
        sample = short.model_copy(deep=True)
        sample.presentation.density = density
        yield density, sample
    short.pdf.pageSize = "Letter"
    yield "letter", short
    long = load(Path("tests/fixtures/long.json"))
    yield "long", long


def inventory():
    records = {}
    for directory in (Path("fonts"), Path("/usr/share/fonts"), Path("/usr/share/texmf/fonts/opentype")):
        for path in sorted(directory.rglob("*")):
            if path.suffix not in {".ttf", ".otf"}:
                continue
            with TTFont(path) as face:
                records[path.name] = {
                    "version": face["name"].getDebugName(5),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "license": face["name"].getDebugName(13),
                }
    return records


if __name__ == "__main__":
    (OUTPUT / "fonts.json").write_text(json.dumps(inventory(), indent=2))
    for name, document in cases():
        (OUTPUT / f"{name}.pdf").write_bytes(render(document))
