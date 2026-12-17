"""Record page fingerprints and embedded face names for synthetic review PDFs."""
import hashlib
import json

import pdfplumber

from .samples import OUTPUT, cases


def fingerprints(path):
    with pdfplumber.open(path) as document:
        return {
            "pdf": hashlib.sha256(path.read_bytes()).hexdigest(),
            "fonts": sorted({c["fontname"] for page in document.pages for c in page.chars}),
            "pages": [
                hashlib.sha256(page.to_image(resolution=120, antialias=True).original.tobytes()).hexdigest()
                for page in document.pages
            ],
        }


if __name__ == "__main__":
    report = {name: fingerprints(OUTPUT / f"{name}.pdf") for name, _ in cases()}
    (OUTPUT / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
