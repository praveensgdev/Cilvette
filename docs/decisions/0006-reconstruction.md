# 0006 · Transient PDF reconstruction

Use the existing pdfplumber parser inside the time-limited subprocess to estimate styled text runs, URI annotations and simple horizontal dividers in page coordinates. Preserve source sizes for reconstruction only. Regular resume templates retain their standard typography. Fixed geometry helps preserve columns and date positions but prevents automatic reflow. Read order and spacing remain heuristic.

Render a trusted Jinja template with escaped text, numeric coordinates, generated colors, allowlisted families and HTTP, HTTPS, mail or telephone links. Deny resource fetching. No source fonts, scripts or HTML are copied. Reopen the output to check page count, non-whitespace character counts, link targets and page overflow. These checks cannot certify visual accuracy or meaning. The browser requires user review and resets approval on a replacement change.

Discard the layout after rendering. An editable fixed-layout format would need its own schema, migrations and portability design. Keep ordinary structured import independent. OCR, DOCX and AI assistance remain separately scoped options.
