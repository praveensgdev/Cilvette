"""Reading-order heuristics for text PDFs. Keep uncertain lines for review."""
import re
from statistics import median
from uuid import uuid4
from io import BytesIO

import pdfplumber

from .portable import ImportIssue, KINDS, draft, section
from .render import Entry, safe_url


def rows_for(page):
    words = page.extract_words(extra_attrs=["fontname", "size"], x_tolerance=2)
    rows = []
    for word in sorted(words, key=lambda w: (w["bottom"], w["x0"])):
        if not rows or abs(rows[-1][0]["bottom"] - word["bottom"]) > 3:
            rows.append([])
        rows[-1].append(word)
    for row in rows:
        row.sort(key=lambda w: w["x0"])
    return rows


def reading_order(rows, width, warnings):
    # A gutter needs repeated wide gaps and substantial text on both sides.
    candidates = []
    for percent in range(25, 76, 2):
        cut = width * percent / 100
        gaps = [i for i, row in enumerate(rows)
                if row[0]["x0"] < cut - 50 and row[-1]["x1"] > cut + 50
                and all(w["x1"] <= cut - 8 or w["x0"] >= cut + 8 for w in row)]
        crossings = sum(any(w["x0"] < cut < w["x1"] for w in row) for row in rows)
        if len(gaps) >= 3 and crossings <= max(2, len(rows) // 10):
            candidates.append((len(gaps), -abs(50-percent), cut, gaps[0]))
    if not candidates:
        return rows
    _, _, cut, start = max(candidates)
    warnings.add("Possible two-column page. Check the reading order and any right-aligned dates.")
    header = rows[:start]
    for left in (True, False):
        for row in rows[start:]:
            part = [w for w in row if (w["x0"] < cut) == left]
            if part:
                header.append(part)
    return header


def pdf_draft(data, warnings):
    if not data.startswith(b"%PDF-"):
        raise ImportIssue("Invalid PDF signature.")
    lines = []
    links = set()
    with pdfplumber.open(BytesIO(data)) as pdf:
        if not 1 <= len(pdf.pages) <= 10:
            raise ImportIssue("Choose a PDF with 1–10 pages.")
        total = 0
        for number, page in enumerate(pdf.pages, 1):
            total += len(page.chars)
            if total > 40000:
                raise ImportIssue("Choose a PDF with at most 40,000 characters.")
            rows = rows_for(page)
            if not rows:
                warnings.add(f"Page {number} has no extractable text.")
                continue
            for row in reading_order(rows, page.width, warnings):
                text = " ".join(w["text"] for w in row).strip()
                if text:
                    lines.append((text, max(w["size"] for w in row),
                                  any("bold" in w["fontname"].lower() for w in row)))
            for link in page.hyperlinks:
                uri = link.get("uri")
                if isinstance(uri, str) and safe_url(uri):
                    links.add(uri)
    if not lines:
        raise ImportIssue("No readable text layer. Scanned PDFs require OCR.")
    doc = draft()
    source = "\n".join(text for text, _, _ in lines)
    if links:
        source += "\n\nLink targets\n" + "\n".join(sorted(links))
        warnings.add("Link targets are listed in the source. Reattach them manually where needed.")
    if len(source) > 100000:
        raise ImportIssue("The extracted text and links exceed the review limit.")
    typical = median(size for _, size, _ in lines)
    current = entry = None
    preamble = []
    for index, (text, size, bold) in enumerate(lines):
        key = text.rstrip(":").casefold()
        prominent = size > typical * 1.12 or bold
        if index == 0 and key not in KINDS and size > typical * 1.35 and len(text) <= 100:
            doc.content.basics.name = text
        elif key in KINDS or (prominent and text.isupper() and len(text) < 48 and current):
            current = section(text.rstrip(":"))
            doc.content.sections.append(current)
            entry = None
        elif current is None:
            preamble.append(text)
        elif re.match(r"^[•▪◦●‣-]\s*", text):
            if not entry:
                entry = Entry(id=uuid4().hex, title="")
                current.entries.append(entry)
            entry.highlights.append(text[1:].strip())
        elif current.kind in ("work", "projects", "education") and prominent and len(text) < 160:
            entry = Entry(id=uuid4().hex, title=text)
            current.entries.append(entry)
        elif entry and entry.highlights:
            entry.highlights[-1] += " " + text
        elif entry and not entry.dates and re.search(r"\b(?:19|20)\d{2}\b", text):
            entry.dates = text
        elif entry:
            entry.description = (entry.description + " " + text).strip()
        else:
            current.text = (current.text + "\n" + text).strip()
    if preamble and doc.content.basics.name and len(preamble) <= 3:
        if len(preamble) > 1 and "@" not in preamble[0]:
            doc.content.basics.label = preamble.pop(0)
        doc.content.basics.contact = " · ".join(preamble)
    elif preamble:
        block = section("")
        block.text = "\n".join(preamble)
        doc.content.sections.insert(0, block)
    if len(doc.content.sections) > 24 or any(
        len(block.entries) > 50 or any(len(entry.highlights) > 60 for entry in block.entries)
        for block in doc.content.sections
    ):
        warnings.add("Too many detected headings or entries. Review the text as one section.")
        doc = draft()
        block = section("")
        block.text = "\n".join(text for text, _, _ in lines)
        doc.content.sections.append(block)
    warnings.add("PDF fields and sections are estimates. Check names, dates, headings and wrapped bullets against the extracted text.")
    return doc, source
