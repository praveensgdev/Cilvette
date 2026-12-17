# Phase 1 verification

Follow the [root instructions](../README.md) in order. The Docker image is the reference environment. Local Python development uses uv sync --locked from backend with Python 3.13. Fontconfig paths target the container. The 60-second command deadline, 768 MiB RAM, two CPU allowance, isolated network and read-only root apply through Compose. Only output is mounted for exchange. Keep private input outside the build context.

## Review protocol

Compare liberation-sans.pdf (control), source-sans-3.pdf, carlito.pdf, inter.pdf and liberation-serif.pdf at equal zoom in the same viewer. These use Standard A4 and identical text. Review accents, bold, italics, wrapping and comfort. Compare compact.pdf and spacious.pdf to the control. Check letter.pdf and both pages of long.pdf for overflow and awkward breaks. Check mail and web link targets without sending messages. Final font and density approval belongs to the owner.

The Linux ARM64 [measurement record](../backend/tests/fixtures/linux-arm64.json) stores the actual PDF subset names, file SHA-256 and 120 dpi antialiased page hashes. The unit suite compares rendered pixels against that provisional record, inspects font streams, links, metadata, dimensions, type sizes, text order and bounds, exercises oversized entries, override precedence, invalid IDs and unsafe input, and compares repeated renders. Inspect intentional changes visually before replacing measured baselines. Viewer anti-aliasing can differ. Other architectures need their own checks.

An initial byte comparison differed. With SOURCE_DATE_EPOCH fixed, two independent Compose sample runs produced matching PDF and page hashes for all nine documents. This measurement applies to this image. Versions for Python libraries are in [pyproject.toml](../backend/pyproject.toml) and [uv.lock](../backend/uv.lock). The [Dockerfile](../Dockerfile) pins Python and uv image digests and principal rendering libraries. Live Debian repositories can retire exact packages. A snapshot mirror and multi-platform validation remain distribution work.

## Extraction trial

The extraction command reads the synthetic control and long PDFs and writes JSON per document with text per page, word boxes, font metadata and timings. Both libraries recovered the accented candidate name and section sequence. pypdf placed bullet markers at page ends on these files. Prefer pdfplumber word positions for further list grouping trials. This small self-generated corpus cannot establish general import accuracy. Scans, columns and external untrusted uploads remain outside this CLI.

## License evidence

See the [dependency review](research.md) for direct packages. fontTools 4.69.1 is MIT. The font [version and checksum manifest](../fonts/manifest.json) covers packaged files including bundled Debian faces. Inter and Source Sans 3 come from Google Fonts with their OFL texts in fonts. Debian fonts-liberation and fonts-crosextra-carlito retain copyright files in /usr/share/doc in the image. The font licenses are OFL 1.1. Debian packaging terms are separate. Include all runtime notices and audit the full image before distribution.
