"""Compare extractors on local synthetic PDFs. Preserve page boundaries."""
import io
import json
import time
from pathlib import Path

import pdfplumber
from pypdf import PdfReader


def extract(data):
    start = time.perf_counter()
    reader = PdfReader(io.BytesIO(data))
    pages = [page.extract_text() for page in reader.pages]
    elapsed = time.perf_counter() - start
    start = time.perf_counter()
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        layout = [page.extract_text() for page in pdf.pages]
        spans = [page.extract_words(extra_attrs=["fontname", "size"]) for page in pdf.pages]
    return {
        "pypdf": pages, "pdfplumber": layout, "words": spans,
        "seconds": {"pypdf": elapsed, "pdfplumber_with_words": time.perf_counter() - start}
    }


if __name__ == "__main__":
    for name in ("liberation-sans", "long"):
        path = Path("/output") / f"{name}.pdf"
        path.with_suffix(".json").write_text(json.dumps(extract(path.read_bytes()), ensure_ascii=False, indent=2))
