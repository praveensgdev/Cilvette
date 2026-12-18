"""Short-lived, network-independent document operations."""
import sys
from io import BytesIO


def extract_pdf(data):
    import pdfplumber

    if not data.startswith(b"%PDF-"):
        raise ValueError
    with pdfplumber.open(BytesIO(data)) as pdf:
        if not 1 <= len(pdf.pages) <= 10:
            raise ValueError
        pages = [page.extract_text().strip() for page in pdf.pages]
    if not any(pages) or sum(map(len, pages)) > 40000:
        raise ValueError
    return "\n\n".join(pages).encode()


if __name__ == "__main__":
    data = sys.stdin.buffer.read()
    if sys.argv[1].startswith("layout:"):
        import json
        from .reconstruct import reconstruct
        result = reconstruct(data, sys.argv[1].split(":", 1)[1])
        result = json.dumps(result).encode()
    elif sys.argv[1].startswith("import-"):
        import json
        from .portable import import_result

        result = json.dumps(import_result(data, sys.argv[1][7:])).encode()
    elif sys.argv[1] == "font":
        import json
        from .design import inspect_font

        result = json.dumps(inspect_font(data)).encode()
    elif sys.argv[1] == "extract":
        result = extract_pdf(data)
    else:
        from .render import Resume, render

        result = render(Resume.model_validate_json(data))
    sys.stdout.buffer.write(result)
