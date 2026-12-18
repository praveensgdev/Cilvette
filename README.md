# VitaCraft

Local-first resume editor with SQLite autosave, three templates and WeasyPrint. Phase 6 candidate 0.1.0-rc.2 is ready for local review. New resumes use Liberation Sans, Standard density and A4.

Run `docker compose up -d --build`, then open [VitaCraft](http://localhost:8080). The first build requires network access. After installation the editor works offline. Compose stores documents in the vitacraft-data named volume. Stop with `docker compose down` to retain it.

Choose **New resume** or **Import resume**. Edit the resume name in the header and use the sections to add content. Drag sections or use their arrow buttons. In narrow windows switch between editing and PDF preview. **Export PDF** downloads the current preview after autosave and rendering finish.

Use **Add degree** in Education to enter the university, graduation year and grade. In Skills, use **Add skill row** for a two-column list. See [education and skills formatting](docs/formats.md#education-and-skills).

Open **Design** to choose Classic Professional, Technical or Modern Minimal. Adjust paper, density, typography, spacing, bullets and dividers. Under Typography, use **Apply to** to target a section. The reset arrows restore inherited settings. **Reset all** restores the initial design and paper size.

Use **Reusable presets** to save a design locally and apply it to another resume. Fonts accepts static Latin TTF and OTF files up to 5 MB per face. Back up the whole data volume to retain uploaded faces and presets together with resumes.

Import VitaCraft JSON or YAML, JSON Resume, simple Markdown or text-based PDFs. Review and correct the draft before saving. Choose **Export file** for editable JSON, YAML or visible Markdown content. See [formats and mapping limits](docs/formats.md).

Choose **Reconstruct PDF** to approximate the original page layout of a text PDF with WeasyPrint. Compare both previews and review font mappings and links before exporting. Reconstruction is temporary. Use **Import resume** to create an editable document. [Reconstruction limits](docs/formats.md#pdf-reconstruction)

## Installation and recovery

See [operations](docs/operations.md) for offline installation, backups, restores, upgrades and rollback. Use the [prebuilt Compose file](distribution/compose.yaml) with an authorized image. No registry release is published. Read [third-party notices](THIRD_PARTY_NOTICES.md) and [release checks](docs/testing.md) before sharing.

## Development

From backend run `uv sync --locked` and `uv run uvicorn vitacraft.api:app --reload` with the native libraries and fonts installed. From frontend run `pnpm install --frozen-lockfile` and `pnpm dev`. Generate gallery thumbnails with `uv run python -m vitacraft.gallery` from backend in a configured font environment. Docker does this automatically. Vite proxies /api to the backend. For canonical rendering use Docker.

See [verification](docs/testing.md), [requirements](docs/requirements.md), [architecture](docs/architecture.md), [roadmap](docs/roadmap.md), [design system](docs/design-system.md), [template contract](docs/template-spec.md) and [design boards](docs/design/README.md).

All rights reserved for original VitaCraft materials. Reuse and redistribution require permission where applicable. Third-party components retain their licenses.
