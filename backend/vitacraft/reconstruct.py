"""Transient, fixed-position reconstruction of text PDFs, separate from resume import."""
import base64
from collections import Counter
from io import BytesIO
import re

import pdfplumber
from weasyprint import HTML

from .design import FONTS
from .pdf_import import reading_order
from .render import deny_fetch, env, safe_url


LAYOUT = env.from_string("""
<!doctype html><meta charset="utf-8"><title>Reconstructed resume</title>
<style>
body {margin:0}
section {position:relative; break-after:page}
section:last-child {break-after:auto}
span,a,i {position:absolute;white-space:pre;line-height:1;text-decoration:none}
{% for page in pages %}
@page sheet{{loop.index}} {size:{{page.width}}pt {{page.height}}pt;margin:0}
{% endfor %}
</style>
{% for page in pages %}
<section style="page:sheet{{loop.index}};height:{{page.height}}pt">
{% for rule in page.rules %}
<i style="left:{{rule.x}}pt;top:{{rule.y}}pt;width:{{rule.width}}pt;height:{{rule.height}}pt;background:{{rule.color}}"></i>
{% endfor %}
{% for run in page.runs %}
{% if run.url %}<a href="{{run.url}}"{% else %}<span{% endif %}
 style="left:{{run.x}}pt;top:{{run.y}}pt;font:{{run.style}} {{run.weight}} {{run.size}}pt/1 '{{run.family}}';color:{{run.color}}">{{run.text}}{% if run.url %}</a>{% else %}</span>{% endif %}
{% endfor %}
</section>
{% endfor %}
""")


def color(value):
    if isinstance(value, (float, int)):
        value = [value] * 3
    if not isinstance(value, (tuple, list)) or len(value) != 3:
        return "#222222"
    return "#" + "".join(f"{round(255 * max(0, min(1, float(n)))):02x}" for n in value)


def family_for(face, fallback):
    normalized = re.sub("[^a-z0-9]", "", face.lower())
    for family in FONTS:
        if normalized.startswith(family.lower().replace(" ", "")):
            return family
    return fallback


def text_runs(page, fallback, faces, warnings):
    words = page.extract_words(extra_attrs=["fontname", "size", "non_stroking_color"],
                               x_tolerance=1.5)
    rows = []
    for word in sorted(words, key=lambda w: (w["bottom"], w["x0"])):
        if not word["upright"] or not 3 <= word["size"] <= 96:
            raise ValueError("Unsupported text geometry")
        if not rows or abs(rows[-1][0]["bottom"] - word["bottom"]) > 2:
            rows.append([])
        rows[-1].append(word)
    if not rows:
        raise ValueError("No text layer")
    if len(page.hyperlinks) > 200:
        raise ValueError("Too many links")
    links = []
    for link in page.hyperlinks:
        url = link.get("uri")
        if isinstance(url, str) and len(url) <= 2048 and safe_url(url) and url.isprintable():
            links.append(link)
        else:
            warnings.add("Some unsafe or unsupported links were omitted.")
    used = set()
    runs = []
    for row in rows:
        row.sort(key=lambda w: w["x0"])
    for row in reading_order(rows, page.width, warnings):
        previous = None
        for word in row:
            x, y = word["x0"], word["top"]
            if not (0 <= x < page.width and 0 <= y < page.height):
                raise ValueError("Text outside page")
            cx, cy = (x + word["x1"]) / 2, (y + word["bottom"]) / 2
            url = None
            for index, link in enumerate(links):
                if link["x0"] <= cx <= link["x1"] and link["top"] <= cy <= link["bottom"]:
                    used.add(index)
                    url = link["uri"]
                    break
            face = word["fontname"].split("+")[-1][:120]
            faces[face] = family_for(face, fallback)
            size = round(word["size"], 3)
            key = face, size, color(word["non_stroking_color"]), url
            gap = x - previous["x1"] if previous else 0
            if previous and key == last_key and -0.5 <= gap <= size * 0.65:
                runs[-1]["text"] += (" " if gap > 0.8 else "") + word["text"]
            else:
                if previous and 0.8 < gap <= size * 0.65:
                    runs[-1]["text"] += " "
                # Measured PDF text-box offset for the bundled Liberation Sans at line-height 1.
                offset = size * 0.05868 if faces[face] == "Liberation Sans" else 0
                runs.append(dict(x=round(x, 3), y=round(y - offset, 3), text=word["text"],
                                 family=faces[face], size=size, color=key[2], url=url,
                                 weight=700 if re.search("bold|black|heavy", face, re.I) else 400,
                                 style="italic" if re.search("italic|oblique", face, re.I) else "normal"))
            previous, last_key = word, key
    if len(used) != len(links):
        warnings.add("Some links could not be attached to text.")
    return runs


def dividers(page):
    previous = None
    for obj in page.lines + page.rects:
        top, height = obj["top"], obj["height"]
        # WeasyPrint may paint a bottom border as two even-odd filled rectangles.
        if (previous and obj["evenodd"] and previous["evenodd"] and obj["fill"]
                and all(obj[k] == previous[k] for k in ("x0", "x1", "top", "non_stroking_color"))):
            top = min(obj["bottom"], previous["bottom"])
            height = abs(height - previous["height"])
        previous = obj
        if 0 <= height <= 2 and 18 <= obj["width"] <= page.width:
            thickness = max(0.25, min(2, height or obj.get("linewidth") or 0.5))
            yield dict(x=obj["x0"], y=top if height else top - thickness / 2,
                       width=obj["width"], height=thickness,
                       color=color(obj["non_stroking_color"] if obj["fill"] else obj["stroking_color"]))


def reconstruct(data, fallback):
    if fallback not in FONTS or not data.startswith(b"%PDF-"):
        raise ValueError("Unsupported input")
    pages, faces, warnings = [], {}, set()
    total = 0
    with pdfplumber.open(BytesIO(data)) as pdf:
        if not 1 <= len(pdf.pages) <= 10:
            raise ValueError("Page limit")
        for page in pdf.pages:
            total += len(page.chars)
            if (total > 40000 or page.rotation or page.bbox[:2] != (0, 0)
                    or not all(144 <= n <= 1440 for n in (page.width, page.height))):
                raise ValueError("Unsupported document")
            if page.images or page.curves:
                warnings.add("Images or vector artwork were omitted.")
            runs = text_runs(page, fallback, faces, warnings)
            rules = list(dividers(page))
            if len(runs) > 800 or len(rules) > 150 or len(faces) > 64:
                raise ValueError("Complex layout")
            pages.append(dict(width=page.width, height=page.height, runs=runs, rules=rules))
    output = HTML(string=LAYOUT.render(pages=pages), url_fetcher=deny_fetch).write_pdf()
    targets = set()
    with pdfplumber.open(BytesIO(output)) as result:
        if len(result.pages) != len(pages):
            raise ValueError("Page count changed")
        for number, (page, model) in enumerate(zip(result.pages, pages), 1):
            expected = Counter(c for run in model["runs"] for c in run["text"] if not c.isspace())
            actual = Counter(c for char in page.chars for c in char["text"] if not c.isspace())
            if expected != actual:
                warnings.add(f"Page {number}: extracted characters changed. Check for missing glyphs.")
            targets.update(link["uri"] for link in page.hyperlinks)
            if {link["uri"] for link in page.hyperlinks} != {r["url"] for r in model["runs"] if r["url"]}:
                warnings.add(f"Page {number}: link targets changed. Verify before sharing.")
            if any(c["x1"] > page.width or c["bottom"] > page.height for c in page.chars):
                warnings.add(f"Page {number}: text extends beyond the page.")
    return {"pdf": base64.b64encode(output).decode(), "faces": faces, "fonts": FONTS,
            "warnings": sorted(warnings), "links": sorted(targets)}
