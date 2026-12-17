# Phase 0 research

## Design references

| Reference | Observation and VitaCraft decision |
| --- | --- |
| Harvard Mignone Center | Clear section names, conventional chronology and scannable achievement bullets suit a broad range of professions. Use that hierarchy for Classic. Use the examples as references only. [Harvard examples](https://careerservices.fas.harvard.edu/resources/bullet-point-resume-template/) |
| Jake’s Resume | Compact, single-column chronology and aligned date metadata help scan early-career software experience. Technical can give projects and skills similar prominence with more generous type and leading. Upstream template is MIT. [Jake’s Resume](https://github.com/jakegut/resume) |
| RenderCV | Theme variety and structured input make it useful for technical and academic users. Its separate content and design model is worth adopting conceptually. Its current repository is MIT and its typesetting engine is outside our rendering path. [RenderCV](https://github.com/rendercv/rendercv) |
| Awesome CV | Accent headings and spaced entry blocks help establish hierarchy. Icon-heavy headers and colored details increase visual density. Modern Minimal can use whitespace and one restrained accent. Upstream template is LPPL-1.3c. [Awesome CV](https://github.com/posquit0/Awesome-CV) |
| Reactive Resume | A self-hosted dashboard, structured editor and template switching are useful workflow references. Its larger collaboration and service model exceeds this MVP. The repository is MIT. [Reactive Resume](https://github.com/reactive-resume/reactive-resume) |
| JSON Resume | Standard field names ease portability. Its theme ecosystem illustrates how styling can vary over common content. Use a versioned import adapter and keep VitaCraft presentation independent. The schema project is MIT. [Schema](https://jsonresume.org/schema) · [Schema source](https://github.com/jsonresume/resume-schema) |

Implement original templates and interface design. Reuse upstream packages at their documented APIs, JSON Resume field conventions through an adapter, and only the shadcn/ui components needed for actual workflows.

## Stable release snapshot

Versions below are the latest stable tags observed in the upstream release views during Phase 0. They establish candidates. The release tags and published platform requirements were checked, while package resolution, transitive licenses and runtime behavior across the selected versions require Phase 1 or Phase 2 tests before pinning.

| Candidate | Observed version | Upstream license |
| --- | --- | --- |
| WeasyPrint | [70.0](https://github.com/Kozea/WeasyPrint/releases/tag/v70.0) | BSD-3-Clause |
| FastAPI | [0.168.2](https://github.com/fastapi/fastapi/releases/tag/0.168.2) | MIT |
| Pydantic | [2.14.4](https://github.com/pydantic/pydantic/releases/tag/v2.14.4) | MIT |
| Jinja2 | [3.1.6](https://github.com/pallets/jinja/releases/tag/3.1.6) | BSD-3-Clause |
| markdown-it-py | [4.4.0](https://github.com/executablebooks/markdown-it-py/releases/tag/v4.4.0) | MIT |
| pypdf | [7.4.1](https://github.com/py-pdf/pypdf/releases/tag/7.4.1) | BSD-3-Clause |
| pdfplumber | [0.11.11](https://github.com/jsvine/pdfplumber/releases/tag/v0.11.11) | MIT |
| uv | [0.13.17](https://github.com/astral-sh/uv/releases/tag/0.13.17) | Apache-2.0 OR MIT |
| React and React DOM | [19.3.1](https://github.com/react/react/releases/tag/v19.3.1) | MIT |
| Vite | [8.4.4](https://github.com/vitejs/vite/releases/tag/v8.4.4) | MIT |
| TypeScript | [7.0.2](https://github.com/microsoft/TypeScript/releases/tag/v7.0.2) | Apache-2.0 |
| Tailwind CSS | [4.3.5](https://github.com/tailwindlabs/tailwindcss/releases/tag/v4.3.5) | MIT |
| shadcn CLI | [4.24.1](https://github.com/shadcn-ui/ui/releases/tag/shadcn@4.24.1) | MIT |
| PDF.js | [6.5.438](https://github.com/mozilla/pdf.js/releases/tag/v6.5.438) | Apache-2.0 |
| pnpm | [12.29.0](https://github.com/pnpm/pnpm/releases/tag/v12.29.0) | MIT |

Start compatibility checks on Python 3.13 and Node 24 LTS. WeasyPrint documents Python 3.10+ and Pango 1.44+ for this version. Confirm Python wheels for both architectures, FastAPI/Pydantic resolution, the Vite React plugin and TypeScript peer ranges, and Vite bundling of the matching PDF.js worker without CDN fetches. Validate shadcn-generated code and its dependencies on the selected React and Tailwind versions. If the newest TypeScript is outside a required peer range, lock the latest supported stable line and document the reason. Use Markdown token restrictions and URL validation before reaching for a separate sanitizer. Choose a safe YAML parser in Phase 4. [WeasyPrint installation and security](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) · [Vite runtime requirements](https://vite.dev/guide/) · [shadcn Vite integration](https://ui.shadcn.com/docs/installation/vite)

## PDF extraction

| Library | Capability and decision |
| --- | --- |
| pypdf | Pure Python, text extraction, PDF objects, page sizes, annotations and font inspection. Use in Phase 1 tests and as the Phase 4 baseline. [pypdf](https://github.com/py-pdf/pypdf) |
| pdfplumber | Character coordinates, fonts and sizes help identify sections and columns, via pdfminer.six. Benchmark when the Phase 4 corpus exists. [pdfplumber](https://github.com/jsvine/pdfplumber) |
| PyMuPDF | Native engine with rich coordinate and font extraction. Available under AGPL-3.0 or a commercial license. Leave out of the proposed distribution. [PyMuPDF upstream](https://github.com/pymupdf/PyMuPDF) |

Benchmark time, peak memory, recovered section order, link capture and heading classification on the same anonymized or synthetic text PDFs. No performance results are available yet. Present extracted content as an editable draft with extraction warnings. Require review before saving and defer scanned PDFs.

## Fonts and ownership

Compare Liberation Sans against a pinned Source Sans 3 release (OFL-1.1) with regular, semibold, bold and italic faces. Evaluate Noto Sans for configured script coverage and Liberation Serif 2.x for a future serif option. Exact font binaries, hashes, script coverage and embedding tests are Phase 1 release artifacts. Register each face with its actual weight and style and ship the corresponding license text. Verify missing glyph and fallback behavior with Fontconfig and the bundled font environment. [Source Sans 3](https://github.com/adobe-fonts/source-sans) · [Noto](https://notofonts.github.io/) · [Liberation Fonts](https://github.com/liberation-fonts/liberation-fonts)

First-party VitaCraft materials carry reserved rights. Keep the GitHub repo and eventual image distribution private or access-controlled if visibility and sharing should require permission. Check actual repository visibility with the owner before any distribution. Maintain third-party notices separately, including the final image’s native package obligations. [GitHub licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
