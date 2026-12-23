# Cilvette

**Upgrading an existing installation?** Save your work and close open editor tabs before switching. Cilvette starts with a new Docker volume by default. You can import your resume JSON files or [reuse the existing library](docs/operations.md#storage-and-cold-backup) to retain custom fonts and saved presets.

Cilvette is a highly configurable, local-first resume builder with SQLite autosave and PDF export powered by WeasyPrint.

Choose from five templates, add and reorder sections, and adjust fonts, colors, spacing, bullets, dividers, and paper size. Fine-tune typography for the whole resume or individual sections, upload custom fonts, and save reusable design presets. Your resume content carries over when you switch templates. See [Using Cilvette](#using-cilvette).

New resumes use Liberation Sans, Standard density and A4.

## Why I built Cilvette

I used LaTeX for my resumes, but the text looked jagged on screen. I tried different fonts, colors, and font sizes, and the PDFs still looked rough to me. Switching PDF rendering engines made a noticeable difference in how the text looked on screen. That experiment led me to build Cilvette, a resume editor that uses HTML and CSS templates and WeasyPrint for both preview and export. PDF.js displays the generated PDF in the editor.

## Install and run locally

You’ll need Git, access to this repository, and a running Docker engine with Linux containers and Docker Compose v2. The first build needs internet access. After that, the editor works offline.

If you already have a checkout, run the Docker commands from the repository root. For a fresh checkout, run the whole block.

```sh
git clone https://github.com/praveensgdev/Cilvette.git
cd Cilvette
docker compose up -d --build --wait
docker compose ps
```

Once the `app` service shows as healthy, open [Cilvette](http://localhost:8080). The `cilvette-app` container uses the `cilvette-network` network and the `cilvette-data` volume by default. It serves the editor and uses embedded SQLite. The volume holds your resumes, presets, and uploaded fonts.

From the same checkout, use `docker compose down` to stop Cilvette and retain the volume. Run `docker compose up -d --wait` to start it again. If startup fails, check `docker compose logs --tail 40 app`.

## Using Cilvette

Choose **New resume** or **Import resume**. Edit the resume name in the header and use the sections to add content. Drag sections or use their arrow buttons. In narrow windows switch between editing and PDF preview. **Export PDF** downloads the current preview after autosave and rendering finish.

Use inline Markdown in body text and highlight bullets. Type `**bold text**` for **bold text** or `*italic text*` for *italic text*.

Use **Add degree** in Education to enter the university, graduation year and grade. In Skills, use **Add skill row** for a two-column list. See [education and skills formatting](docs/formats.md#education-and-skills).

In Projects, use **Add project**. Add an optional project type or organization, dates, location, and project details such as tools or methods. Use **Highlights** for bullet points. [Project formatting](docs/formats.md#projects)

Open **Design** to choose Classic Professional, Modern Minimal, Navy Sidebar, Technical or Technical Profile. Adjust paper, density, typography, spacing, bullets and dividers. Under Typography, choose an element to adjust its text case and letter spacing. Use **Apply to** to target a section. The reset arrows restore inherited settings. **Reset all** restores the initial design and paper size.

Under **Spacing, dividers and bullets**, use **Entry gap** to change the spacing between entries in the same section, including jobs, projects and degrees. **Section gap** sets the spacing before section headings.

Classic Professional uses subtle section rules and left-aligned experience dates. Technical uses a centered header, uppercase section headings, and square bullets.

Technical Profile pairs the role with a right-aligned date, then the company with a right-aligned location. It uses close-set bullets and more space before each section heading. Saved design overrides still apply when you switch templates.

Navy Sidebar places contact details, Education and Skills sections on the left. The name, professional title, summary, experience, projects and custom sections appear on the right. Add separate contact lines in **Personal information**, or add a Skills section titled Languages or Tools to give it a separate heading in the sidebar.

Use **Reusable presets** to save a design locally and apply it to another resume. **Design → Font family** includes Latin Modern Roman, Lato, and Open Sans. The Fonts panel accepts static Latin TTF and OTF files up to 5 MB per face. Back up the whole data volume to retain uploaded faces and presets together with resumes.

Import Cilvette JSON or YAML, JSON Resume, simple Markdown or text-based PDFs. Review and correct the draft before saving. Choose **Export file** for editable JSON, YAML or visible Markdown content. See [formats and mapping limits](docs/formats.md).

Choose **Reconstruct PDF** to approximate the original page layout of a text PDF with WeasyPrint. Compare both previews and review font mappings and links before exporting. Reconstruction is temporary. Use **Import resume** to create an editable document. [Reconstruction limits](docs/formats.md#pdf-reconstruction)

## Offline installation and recovery

See [operations](docs/operations.md) for offline installation, backups, restores, upgrades and rollback. Use the [prebuilt Compose file](distribution/compose.yaml) with an authorized image. No registry release is published. Read [third-party notices](THIRD_PARTY_NOTICES.md) and [release checks](docs/testing.md) before sharing.

## Development

From backend run `uv sync --locked` and `uv run uvicorn cilvette.api:app --reload` with the native libraries and fonts installed. From frontend run `pnpm install --frozen-lockfile` and `pnpm dev`. Generate gallery thumbnails with `uv run python -m cilvette.gallery` from backend in a configured font environment. Docker does this automatically. Vite proxies /api to the backend. For canonical rendering use Docker.

See [verification](docs/testing.md), [requirements](docs/requirements.md), [architecture](docs/architecture.md), [roadmap](docs/roadmap.md), [design system](docs/design-system.md), [template contract](docs/template-spec.md) and [design boards](docs/design/README.md).

Use of Cilvette's original materials requires prior written permission as described in the [LICENSE](LICENSE). Third-party components retain their own licenses. See [third-party notices](THIRD_PARTY_NOTICES.md).
