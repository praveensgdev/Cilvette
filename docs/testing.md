# Phase 2 verification

Run from the project root after building. Tests use a temporary SQLite database. The optional sample commands mount a local output folder writable by UID 10001.

```sh
docker compose run --rm app python -m unittest discover -s tests -v
mkdir -p output
docker compose run --rm -v "$PWD/output:/output" app timeout 60 python -m vitacraft.samples
docker compose run --rm -v "$PWD/output:/output" app timeout 60 python -m vitacraft.extract
docker compose run --rm -v "$PWD/output:/output" app timeout 60 python -m vitacraft.verify
```

For browser verification create a synthetic resume, edit several fields quickly, wait for Saved locally and preview completion, switch pages, export and compare with the preview. Duplicate it, edit the copy, and reopen both after container replacement. In two tabs confirm stale edits offer save as copy. Check cancellation of import leaves the list intact. Verify an oversized document reports a recoverable error.

The web service caps each rendering or extraction job at 15 seconds and runs one at a time. Compose limits memory and CPU and mounts /data for persistence. Local development uses uv sync --locked in backend. The canonical font configuration targets the container.

## Review protocol

Compare liberation-sans.pdf (control), source-sans-3.pdf, carlito.pdf, inter.pdf and liberation-serif.pdf at equal zoom in the same viewer. These use Standard A4 and identical text. Review accents, bold, italics, wrapping and comfort. Compare compact.pdf and spacious.pdf to the control. Check letter.pdf and both pages of long.pdf for overflow and awkward breaks. Check mail and web link targets without sending messages. The owner selected Liberation Sans and Standard density as the current defaults.

The Linux ARM64 [measurement record](../backend/tests/fixtures/linux-arm64.json) stores the actual PDF subset names, file SHA-256 and 120 dpi antialiased page hashes. The unit suite compares rendered pixels against that provisional record, inspects font streams, links, metadata, dimensions, type sizes, text order and bounds, exercises oversized entries, override precedence, invalid IDs and unsafe input, and compares repeated renders. Inspect intentional changes visually before replacing measured baselines. Viewer anti-aliasing can differ. Other architectures need their own checks.

The synthetic A4 samples for Latin Modern Roman, Lato and Open Sans check embedded regular, bold and italic faces, selectable text and links. Glyph coverage and pagination still depend on the chosen font and resume content. Latin Modern Roman is used for text in WeasyPrint’s HTML and CSS renderer, so it follows that renderer’s layout and line breaking.

An initial byte comparison differed. With SOURCE_DATE_EPOCH fixed, two independent Compose sample runs produced matching PDF and page hashes for all nine documents. This measurement applies to this image. Versions for Python libraries are in [pyproject.toml](../backend/pyproject.toml) and [uv.lock](../backend/uv.lock). The [Dockerfile](../Dockerfile) pins Python and uv image digests and principal rendering libraries. Live Debian repositories can retire exact packages. A snapshot mirror and multi-platform validation remain distribution work.

## Extraction trial

The extraction command reads the synthetic control and long PDFs and writes JSON per document with text per page, word boxes, font metadata and timings. Both libraries recovered the accented candidate name and section sequence. pypdf placed bullet markers at page ends on these files. Prefer pdfplumber word positions for further list grouping trials. This small self-generated corpus cannot establish general import accuracy. Scans, columns and external untrusted uploads remain outside this CLI.

## License evidence

See the [dependency review](research.md) for direct packages. fontTools 4.69.1 is MIT. The font [version and checksum manifest](../fonts/manifest.json) covers packaged files including bundled Debian faces. Inter and Source Sans 3 have OFL texts in fonts. The Debian font packages retain their copyright files in /usr/share/doc in the image. See the [distribution inventory](../THIRD_PARTY_NOTICES.md) for font licenses and notice locations. Include all runtime notices and audit the full image before distribution.

## Phase 3 checks

The Docker suite includes all 30 combinations of five templates, three densities and two page sizes. It checks content preservation, distinct page images, CSS rejection, role precedence, preset persistence and conflict handling, and a private test upload using an installed OFL monospace font. The latter checks both the internal font ID and equal advance widths. Classic keeps the original ARM64 pixel comparison. Technical, Modern Minimal and Navy Sidebar await owner visual approval.

In a fresh resume, check Classic Professional, Standard, Liberation Sans and A4. Switch to Modern Minimal, Spacious, Inter and Letter. Reopen and verify those choices. For presets with repeated custom sections verify destination order. Use the reset arrow on a section heading and confirm its global style returns.

For Navy Sidebar, the synthetic pagination test checks both columns across pages, contact links, and hidden sections. Continuation pages keep the same column widths, so a sidebar with no remaining content leaves an empty navy stripe. Text extraction order depends on how the external reader interprets the two columns. Review imported text and saved color overrides after switching to the dark sidebar.

The Projects rendering check covers each template with filled, empty, and whitespace-only details. It measures the separation from the first highlight and confirms the title retains its project type or organization. Long details wrap like body text, so their height depends on the font and column width.

Entry gap checks measure the PDF positions of jobs, projects and degrees at the template default, zero and a custom spacing. They also check that changing entry gap preserves the gap before the next section. The control sets the margin between entries. Text line height and margins inside an entry also contribute to visible spacing.

Technical Profile checks Experience row alignment, omission of empty rows, and its section and bullet spacing relative to Technical. Long fields wrap within each side of the row. Legacy entries with precombined fields print their text as saved.

## Phase 4 checks

The portability suite exercises native document round trips including Unicode and hidden styling, invalid versions, unsafe YAML, malformed files, missing font references, JSON Resume mapping, Markdown visibility, and single-column, two-column, multipage and image-free blank PDFs. It also confirms that review writes no resume and that repeating the initial save with identical data creates a single record. Use the [format guide](formats.md) to exercise the source comparison, cancellation and corrections in the UI.

## Phase 5 release checks

Run from the repository root on a clean Docker engine.

```sh
docker compose build
docker compose run --rm -e VITACRAFT_DATA=/tmp/check app python -m unittest discover -s tests -v
sh tests/deployment/smoke.sh
python3 distribution/package.py
```

The maintainer scripts need Python 3.11+ and a POSIX shell. The smoke test creates isolated containers and volumes with unique names and removes them on exit. It disables networking, uploads an installed test face, stores a preset and imported document, recreates the container, backs up, restores and verifies selectable PDF text. Packaging writes a fresh directory under output and refuses to overwrite a prior build. Verify its checksums and follow [operations](operations.md) on a separate host. Run the manual distribution workflow for native Linux runners where available. It does not upload or publish anything.

| Platform | Local results for 0.1.0-rc.1 |
| --- | --- |
| macOS ARM64, OrbStack, Linux ARM64 | 25 passed including visual baseline. Offline recovery and packaged image save/load, Compose health and bind-mounted recovery passed on an alternate loopback port. |
| Same host, emulated Linux AMD64 | 24 passed, ARM64 pixel baseline skipped. Offline recovery passed. Standalone tests without Compose tmpfs reported Fontconfig cache warnings. |
| Native AMD64, Linux host, Windows Docker Desktop, hosted CI | Pending. Repeat clean installation, restart, upgrade on a copy, restore, preview and PDF export on each. |

Before sharing, review the packaged notices, native and transitive source obligations and security advisories for each architecture. Obtain owner authorization for recipients and terms. A future registry release should use Buildx for linux/amd64 and linux/arm64, verify clean pulls on both architectures and record the multi-platform digest in the delivered configuration. Registry verification is pending.

## Phase 6 reconstruction

The Linux ARM64 0.1.0-rc.2 build passed 29 tests and the offline replacement and recovery drill. The Classic synthetic fixture checks extracted words, link targets, five dividers, dimensions and word positions (2 pt horizontal and 0.3 pt vertical tolerance). Additional synthetic files exercise a two-column layout, blocked file links, escaped markup, fallback selection, two pages, blank input and invalid data. These bounds describe the fixture only.

For manual review, export a synthetic resume and select Reconstruct PDF. Compare both canvases, check links and enable export. Change the fallback and confirm approval resets. Verify a download in the target browser and compare longer resumes page by page. Check the editor preview separately after changes to the shared PDF.js viewer. Repeat platform checks before distribution.
