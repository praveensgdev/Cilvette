# VitaCraft

Local-first resume editor with SQLite autosave, three templates and WeasyPrint. Phase 3 is ready for review. New resumes use Liberation Sans, Standard density and A4.

Run `docker compose up -d --build`, then open [VitaCraft](http://localhost:8080). The first build requires network access. After installation the editor works offline. Compose stores documents in the vitacraft-data named volume. Stop with `docker compose down` to retain it.

Choose **New resume** or **Import PDF**. Edit the resume name in the header and use the sections to add content. Drag sections or use their arrow buttons. In narrow windows switch between editing and PDF preview. **Export PDF** downloads the current preview after autosave and rendering finish.

Open **Design** to choose Classic Professional, Technical or Modern Minimal. Adjust paper, density, typography, spacing, bullets and dividers. Under Typography, use **Apply to** to target a section. The reset arrows restore inherited settings. **Reset all** restores the initial design and paper size.

Use **Reusable presets** to save a design locally and apply it to another resume. Fonts accepts static Latin TTF and OTF files up to 5 MB per face. Back up the whole data volume to retain uploaded faces and presets together with resumes.

Simple PDF import accepts text PDFs up to 5 MB, 10 pages and 40,000 characters. Check the extracted text before saving. It becomes one editable custom section. Markdown syntax is interpreted. Complex layouts, automatic section mapping, styling and link recovery are outside this import mode.

## Development

From backend run `uv sync --locked` and `uv run uvicorn vitacraft.api:app --reload` with the native libraries and fonts installed. From frontend run `pnpm install --frozen-lockfile` and `pnpm dev`. Generate gallery thumbnails with `uv run python -m vitacraft.gallery` from backend in a configured font environment. Docker does this automatically. Vite proxies /api to the backend. For canonical rendering use Docker.

See [verification](docs/testing.md), [requirements](docs/requirements.md), [architecture](docs/architecture.md), [roadmap](docs/roadmap.md), [design system](docs/design-system.md), [template contract](docs/template-spec.md) and [design boards](docs/design/README.md).

All rights reserved for original VitaCraft materials. Reuse and redistribution require permission where applicable. Third-party components retain their licenses.
