# VitaCraft architecture review
> Historical Phase 0 proposal. [Accepted amendments](decisions/0002-rendering-gate.md), [roadmap](roadmap.md) and [print design](design-system.md) supersede its status, naming, scope and defaults.


**Phase 0 · 18 December 2026 · Approved with amendments**

VitaCraft is the current application name. This review proposes a single local application with a versioned resume document, one WeasyPrint rendering path and a PDF.js viewer. The first engineering milestone is a repeatable PDF quality test. The first usable editor follows once that test passes.

Phase 1 was authorized under ADR 0002. The original Phase 0 analysis below records the proposal at the time of review.

## 1. Problem and intended experience

Matching font names, measurements and colors in XeLaTeX did not reproduce the reading comfort the owner experienced with WeasyPrint. That observation establishes a renderer preference. It does not isolate the cause of the difference. Font files, shaping, line breaks, viewer zoom and screen rendering are variables to record. The Gemini PDF and recreation are private comparison material. Their fractional type sizes are outside the design specification.

A person opens a local dashboard, duplicates an existing resume for a role or starts a blank one, edits structured sections and checks the resulting pages alongside the form. They can switch designs without rewriting content, correct an import before saving, and take away a text PDF or an editable configuration. Once installed, all core operations work with internet access disabled.

**Hard constraints** include WeasyPrint as sole PDF generator, PDF.js displaying its actual output, selectable text, embedded fonts, working links, sensible reading order, explicit density changes, multipage support, private local storage and permission-controlled first-party reuse. Measure extraction quality on representative files. Universal ATS compatibility is outside the acceptance criteria.

**Scope boundary.** Phase 1 proves rendering. Phase 2 delivers the editor MVP. The full three-template experience, imports and packaged distribution follow in Phases 3–5. DOCX, OCR, AI, reconstruction, history, job-specific variant tracking, public hosting and collaboration are optional later work. Ordinary duplication belongs in the MVP. PostgreSQL, Redis, external workers and account infrastructure lack a current workload requirement.

## 2. Technology choices

The [release and license inventory](research.md) records candidate versions and upstream links. It is a historical snapshot. Before adopting each dependency, check published stable releases, runtime and peer constraints, advisories, license files and platform artifacts. Resolve and test the exact graph, including generated UI dependencies and native packages. No version set has passed that gate yet.

| Proposed technology | Responsibility and rationale | Alternative or cost |
| --- | --- | --- |
| React, React DOM, TypeScript | Typed form state, accessible controls and viewer lifecycle. Generate API types from the backend schema and check drift in CI. | Vanilla JS requires more manual synchronization. Static types still need runtime input validation. |
| Vite, Node, pnpm | Local hot reload, bundled PDF worker, production assets and frozen frontend installs. | A full server-rendered framework adds a second server model. npm is viable but pnpm is preferred. |
| Tailwind CSS, selected shadcn/ui components | App spacing, dialogs, menus and form primitives maintained locally. | Hand-built controls add keyboard and focus work. Copied components require update and notice tracking. |
| Python, FastAPI, Uvicorn | Typed HTTP endpoints and static hosting through one ASGI process. | Django supplies administration and an ORM beyond the local MVP. CPU-heavy work must leave the event loop. |
| Pydantic, JSON Schema, OpenAPI | Validate documents, expose API contracts and locate invalid fields. | Separate handwritten client and server schemas can drift. |
| uv | Pin Python and resolve production and test groups reproducibly. | pip plus manually maintained constraints adds synchronization work. |
| Markdown-it-py, Jinja2, HTML and print CSS | Parse limited formatting into permitted tokens, combine escaped data with trusted templates and express paged layout. | Arbitrary user HTML increases the input surface. A separate sanitizer is warranted if the token subset expands. |
| WeasyPrint, Pango, HarfBuzz, FreeType, Fontconfig, fontTools | Generate PDFs, shape text, resolve approved faces and inspect font metadata. | Native versions affect layout. Chromium printing, Puppeteer, Playwright PDF generation, ReportLab and LaTeX are excluded by requirement. |
| PDF.js via pdfjs-dist | Local worker, canvas, selectable text layer and safe link overlays from returned PDF bytes. | Embedded browser viewers expose inconsistent controls. |
| SQLite via Python sqlite3 and volume-backed files | Transactional document writes and indexed lists with a simple local backup boundary. | Loose JSON files complicate concurrent edits. PostgreSQL becomes relevant for simultaneous hosted users. |
| JSON, YAML, structured Markdown | Native interchange plus editable text formats. Evaluate PyYAML with restricted loading against ruamel.yaml if comment preservation becomes important. | YAML introduces type coercion and resource limits. JSON is the canonical representation. |
| pypdf, candidate pdfplumber | PDF object verification and layout-aware import respectively. | PyMuPDF has a separate licensing decision. See §7. |
| Docker, Compose, optional GHCR | Reproducible Linux rendering environment, one local service, controlled image distribution. | Native end-user installs transfer dependency management to each OS. |
| Git, pytest, HTTPX, Vitest, Testing Library and browser E2E tooling | Versioned decisions, unit/API tests, component tests and realistic workflow checks. | Begin with tests for the active phase. Browser automation may exercise the UI only. Evaluate a pinned test-only PDF rasterizer such as PDFium before baseline approval. |

## 3. System architecture

### 3.1 High-level system

```mermaid
flowchart LR
  U[Local user] --> B[Browser]
  B <-->|Same-origin HTTP| A[FastAPI]
  A --> S[Bundled React assets]
  A --> D[Document service]
  D --> R[Repository]
  R --> Q[(SQLite)]
  D --> F[Local asset store]
  A --> G[Render coordinator]
  G --> W[Short-lived WeasyPrint process]
  T[Trusted templates and registered fonts] --> W
  W -->|PDF bytes| A
  A --> I[Bounded import process]
  I -->|Draft and warnings| A
```

The API owns storage. Rendering receives a snapshot and approved resources. Import returns a draft without database write access. Child processes have a job lifetime inside the app container. There is no independently deployed job service.

### 3.2 Responsibility boundaries

```mermaid
flowchart TB
  subgraph Browser
    H[Dashboard] --> E[Editor draft]
    C[Template and design controls] --> E
    E --> L[Save and preview coordinators]
    V[PDF.js viewer and download]
  end
  subgraph Backend
    A[API validation] --> M[Document rules and migrations]
    M --> P[SQLite repository and assets]
    A --> J[Style resolution and rendering]
    K[Template and font catalogs] --> J
  end
  L -->|Conditional writes or render snapshot| A
  K -->|Available choices| C
  J -->|PDF response| V
  P -->|Revision and saved document| E
```

The UI can validate obvious field errors immediately. The server determines supported settings, document validity and final style resolution. UI CSS never enters the print stylesheet.

### 3.3 Editing and PDF generation

```mermaid
sequenceDiagram
  actor User
  participant UI as Editor
  participant API as FastAPI
  participant DB as SQLite
  participant Render as WeasyPrint job
  participant View as PDF.js
  User->>UI: Edit draft and increment generation
  par Serialized autosave
    UI->>API: PUT snapshot with If-Match
    API->>DB: Update where revision matches
    DB-->>API: Updated row or conflict
    API-->>UI: New revision or 412
  and Debounced preview
    UI->>API: POST render snapshot
    API->>Render: Validated document and resources
    Render-->>API: PDF bytes or diagnostic
    API-->>UI: Response for request generation
    alt Current document and generation
      UI->>View: Load PDF copy and paint
    else Superseded request
      UI->>UI: Discard result
    end
  end
  User->>UI: Export PDF
  UI->>UI: Flush save and ensure matching render
  UI-->>User: Download matching PDF bytes
```

### 3.4 PDF import and optional reconstruction

```mermaid
flowchart TD
  A[Local PDF] --> B[Validate and bound parsing]
  B --> C{Usable text layer?}
  C -->|No| D[Explain scan or extraction limitation]
  C -->|Yes| E[Text runs, boxes, fonts and links]
  E --> F[Group lines and infer sections]
  F --> G[Editable structured draft]
  G --> H[Review text, order and missing fields]
  H --> I[Choose native template]
  I --> J[WeasyPrint preview]
  E -. Optional later mode .-> K[Infer blocks and approximate styles]
  K --> L[Constrained layout draft]
  L --> M[Review substitutions and page breaks]
  M --> J
  J --> N{User confirms?}
  N -->|Yes| O[Save new document]
  N -->|Revise| P[Return to relevant draft]
```

### 3.5 Development environment

```mermaid
flowchart LR
  B[Browser] --> V[Vite on localhost 5173]
  N[pnpm and Node] --> V
  V -->|Proxy /api| A[FastAPI on localhost 8000]
  U[uv and Python] --> A
  A --> D[(Development SQLite and assets)]
  A --> W[Local WeasyPrint and native libraries]
  X[Synthetic fixtures] --> T[Canonical Linux rendering tests]
```

### 3.6 Production build and deployment

```mermaid
flowchart TB
  subgraph Build
    N[Node stage with pnpm] -->|Static dist| R[Runtime assembly stage]
    P[Python stage with uv] -->|Locked environment| R
    F[Linux base, native packages and font files] --> R
    R --> I[Final app image per architecture]
  end
  I -->|Optional publish| G[Private registry image index]
  G -->|Pull matching image| L[Local image]
  I -->|Local build| L
  L -->|Compose starts container| A
  subgraph C[One running app container]
    A[Non-root FastAPI and static assets] --> W[Transient render or import job]
  end
  B[Browser via 127.0.0.1 port 8080] --> A
  A <-->|Mount at /data| V[(Named volume with SQLite and assets)]
```

Build stages produce files for the final image. An image is an immutable distribution artifact. Compose creates a running container from it. The named volume survives container replacement. The registry is involved in delivery only. [Docker build stages](https://docs.docker.com/build/building/multi-stage/)

## 4. Documents, persistence and migrations

### Canonical contract

One portable UTF-8 JSON object represents one resume. This illustrative fragment shows the proposed field boundaries. Final validation rules and generated schemas belong to Phase 1.

```json
{
  "schemaVersion": 1,
  "name": "Platform engineering",
  "content": {
    "basics": {"name": "Alex Lee", "label": "Engineer"},
    "sections": [{
      "id": "s1", "kind": "work", "title": "Experience",
      "entries": [{
        "id": "e1", "name": "Example Works", "position": "Engineer",
        "startDate": "2024-03", "ongoing": true,
        "highlights": ["Reduced **build time** by 20%."]
      }]
    }]
  },
  "presentation": {
    "template": {"id": "classic-professional", "version": "1.0.0"},
    "density": "standard", "order": ["s1"], "hidden": [],
    "global": {}, "sections": {"s1": {"heading": {"color": "#254438"}}}
  },
  "pdf": {"pageSize": "A4"}
}
```

- The dashboard title is distinct from the candidate name and optional PDF title. Local row IDs, revisions, paths and timestamps stay outside interchange files.
- Use a discriminated union for summary text, skill groups, work, education, certificates, projects, publications, languages, awards and custom entries. Preserve year, month or day precision. An unknown end date and an explicitly ongoing role have different meanings. Allow incomplete drafts while rejecting malformed values.
- Use stable IDs scoped to a document. Entry order lives in the content array. Presentation order references section IDs, appending unlisted sections in content order. Reject duplicate IDs and flag dangling references during import. Remove associated overrides atomically when deleting a section. Duplicating a resume assigns a new row ID and preserves its internal references.
- Store Markdown source only in designated prose and bullet fields. Treat names, dates, labels and link destinations as typed plain values. Serialize the same native model to JSON and safe YAML. JSON Resume is a separate adapter with a mapping report for unsupported fields. See §7.

### SQLite model and writes

| Table | Proposed fields and invariants |
| --- | --- |
| resumes | id primary key, document_json, title, revision, created_at, updated_at. Index updated_at and id for deterministic dashboard ordering. Derive title from the document in the same transaction. |
| assets | id, unique digest, generated storage key, type, size, metadata_json and creation date. Store files under the volume using server-generated names. |
| resume_assets | Composite key of resume_id and asset_id with foreign keys. Prevent removal of referenced files. |
| presets, settings | Versioned preset JSON by ID and name, plus preferences keyed by setting. Applying a preset copies values into the document so later changes cannot silently reflow it. |
| schema_migrations | Ordered database migration ID and application time. Keep separate from document and template versions. |

Use parameterized SQLite statements, foreign keys enabled per connection, short transactions and a bounded busy timeout. List metadata without loading every document. GET returns an ETag derived from revision. PUT and DELETE require If-Match. Update by ID and revision in a single statement, incrementing revision on success. Distinguish missing records from conflicts. Duplicate the saved snapshot and its asset references in one transaction. Protect retried creates and duplicates with a client operation ID and a uniqueness check.

Stage uploads on the same filesystem, validate, compute the digest and atomically move the file before committing references. A crash may leave an unreferenced file. Reconcile abandoned files after a grace period, with a final reference check. Include preset dependencies in asset checks. Avoid holding a database transaction while rendering.

For a schema upgrade, read the declared version, validate the old shape, apply ordered transformations and validate the result. Reject future versions with an actionable error. Run database changes against a backed-up volume before serving requests. Record successful steps transactionally, stop on failure and test reopening the previous backup. Preserve the original external file. A missing template version requires an explicit replacement or compatible migration with preview.

## 5. Template and font architecture

```text
templates/classic-professional/
  manifest.json       ID, package version, engine contract, supported fields and layouts
  resume.html.j2      Semantic document structure and reusable entry blocks
  print.css           Scoped print rules, named style tokens and page breaks
  defaults.json       Default token values and supported density adjustments
  thumbnail.png       Synthetic PDF-derived preview
  NOTICE.md           Authorship, sources, licenses and asset attribution
```

At startup, scan the trusted packaged directory, validate manifests and defaults, require unique ID/version pairs and resolve paths inside each package. Reject incompatible contract versions and unsafe paths. Fail the build for a broken bundled package. Expose the validated catalog via a read-only API. A new package using existing view-model fields and tokens needs contract tests and a rebuild. New data semantics or rendering primitives require a versioned contract extension. Never execute imported Jinja from resume files.

Classic Professional uses a single reading column, strong chronology and modest rules inspired by professional career-service examples. Technical emphasizes projects, concise stack labels and impact, taking hierarchy cues from Jake’s Resume. Modern Minimal uses whitespace and restrained accents. Preserve all content on switches, including unsupported overrides. Surface unsupported features and use a generic entry block for custom sections. Compare every design on the same resumes and review its provenance before shipping. [Reference analysis](research.md)

**Cascade.** Resolve package defaults → selected density → document-wide role tokens → section-specific role tokens. Validate values and units against the manifest. Reset removes one key, one section map or all design overrides as selected. Show the effective inherited value. Preserve unsupported settings as dormant data. Advanced CSS requires a parsed, scoped set of permitted selectors and declarations with resource-bearing constructs prohibited. Unrestricted CSS remains an unresolved safety decision.

| Print role | Proposed default |
| --- | --- |
| Candidate name and professional title | 24 and 14 pt |
| Section heading | 12 pt |
| Company, job title and body | 11 pt |
| Skills, certifications, contact, dates and location | 10 pt |

| Density | Body | Margins | Body line height | Section gap |
| --- | --- | --- | --- | --- |
| Compact | 10 pt | 16 mm | 1.25 | 12 pt |
| Standard | 11 pt | 18 mm | 1.35 | 16 pt |
| Spacious | 11 pt | 22 mm | 1.45 | 24 pt |

Start with 4/8/12/16/24 pt spacing increments. Support explicit fine adjustments. Apply A4 and Letter independently. A page target triggers a warning only. Preserve the chosen font size, leading and margins on overflow.

**Font registry.** Start by testing static Source Sans 3 regular, semibold, bold and matching italic faces. Evaluate Liberation Serif for traditional layouts, Carlito and Liberation Sans for familiar metrics, Inter, Roboto and Lato for sans alternatives, and Noto families for additional scripts. Verify each exact file, release, checksum, license, permitted embedding, weight, style and glyph coverage. Record ordered fallbacks and expose only registered faces. Keep user fonts local and exclude their binaries from portable files by default. Show missing fonts and ask the user to accept substitutions. No font has yet passed the embedding tests. [Source Sans 3 upstream](https://github.com/adobe-fonts/source-sans)

## 6. Rendering and quality controls

1. POST /api/render accepts a bounded draft snapshot. Validate document version, references, Markdown limits, page size and catalog compatibility. Return field diagnostics for invalid inputs.
2. Resolve style tokens and visible sections without mutating the saved document. Parse Markdown with raw HTML and images disabled. Emit only escaped text, paragraphs, lists, emphasis, strong text and validated links from permitted tokens. Check decoded URL schemes against HTTP, HTTPS, mailto and tel. Reject ambiguous or dangerous destinations.
3. Render trusted Jinja with autoescaping and strict missing-variable handling. Grant safe HTML status only to the constrained Markdown output. Generate validated CSS custom properties and explicit page rules. Keep DOM order aligned with reading order. Set document title, author and language from intended export fields.
4. Use a private Fontconfig configuration and one WeasyPrint font configuration shared across the document and stylesheets. Map registered face identifiers to approved bytes. Use explicit fallbacks, detect missing glyphs and verify actual embedded streams, including descendant fonts. Keep hyperlinks as PDF annotations without retrieving destinations.
5. Apply break avoidance after headings and within short entries, allow long entries to flow, and test widows, orphans and long URLs. Check for clipping, blank trailing pages and isolated headings on both paper sizes.
6. Run the render in a bounded child process. Limit input bytes, node count, wall time, CPU, memory, output size and concurrent jobs. Reap terminated children and remove temporary files. A browser abort alone cannot enforce a server deadline. Return actionable errors for invalid input, saturation and timeout. Measure limits using the fixture corpus. [WeasyPrint guidance](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)
7. Return application/pdf with private no-store handling. Keep the latest successful bytes in memory. Give PDF.js a separate buffer so worker transfer cannot detach the download copy. Render visible pages first, with text and link layers. Bundle the matching worker and required support assets locally.
8. Increment generation on every edit or document switch, before the debounce timer fires. Cancel obsolete requests and paints. Check document ID and generation after every asynchronous stage, including failures. Keep a labeled last-good page during updates. Preserve page and zoom where possible. Clamp to the final page when the count falls.
9. For export, capture the intended draft, flush pending saves and require its matching successful render. Compare the normalized payload, resolved template and font digests, and renderer build identity. Reuse those exact bytes. If dependencies changed, present the refreshed preview before download. Never silently export an older successful page after an error.

**Quality gate.** Establish synthetic one-page and known multipage baselines, then add an oversized entry, boundary heading, Unicode, missing glyphs, long links, empty sections and hostile Markdown. Check page dimensions and approved counts, extracted text in order, annotation targets, expected font streams, metadata and absence of clipping. Rasterize at a fixed resolution with a pinned test renderer, retain per-page differences and require human review of baseline changes. Choose tolerance only after measuring repeated renders. A stable screenshot can still hide broken text extraction.

Use one canonical Linux image and record font hashes, native package versions, renderer version, CPU and rasterizer. Compare AMD64 and ARM64 separately before sharing baselines. Inspect PDF.js and a desktop viewer at matching zoom and display scale. Collect cold and warm p50/p95 latency and peak memory before setting service budgets. Owner review of real exported PDFs remains necessary for perceived comfort.

## 7. Import and portability

Each adapter produces a candidate document, source locations, unmapped material and warnings. Parse temporarily, show a review screen and commit a new document only on confirmation. Cancel discards the staged result. Never infer missing facts. Re-importing a portable file assigns a new database identity.

| Input | Processing and failure behavior |
| --- | --- |
| Native JSON | Validate encoding, reject duplicate keys, detect schema version, migrate and validate. Report unknown fields before dropping any information. Export the complete portable contract. |
| JSON Resume | Detect basics and standard arrays, map basics.summary to a summary section, work highlights to Markdown-safe bullets and skills keywords to groups. Preserve source precision and report unsupported extensions. Ask for a format choice if detection is ambiguous. Native export retains design metadata. [JSON Resume schema](https://jsonresume.org/schema) |
| YAML | Accept one document with JSON-compatible values, reject custom tags, duplicate keys, anchors and aliases, cap nesting and size, and preserve date-like strings. Export with explicit quoting where scalar interpretation could change. |
| Structured Markdown | Parse front matter, structural headings and metadata separately from prose. Report malformed blocks with line numbers. Arbitrary free-form documents require manual mapping. |
| Text PDF | Validate signature and parser readability, enforce page and decompression limits in isolation, extract spans and links, group by coordinates, detect heading candidates and dates, and retain the original text for uncertain regions. Handle encrypted or scanned files with an explicit limitation. |

**Proposed Markdown v1.** YAML front matter carries schemaVersion, name, basics, presentation and pdf. A level-two heading such as `## Experience {work:s1}` starts a section. A level-three heading such as `### Engineer {entry:e1}` starts an entry. A fenced `vitacraft-meta` YAML block immediately after a heading holds remaining typed fields. The work entry heading supplies position, the metadata supplies employer and dates, and a top-level list supplies highlights. A summary uses paragraphs. For other kinds, declare heading-to-field mappings in the schema and place fields without a unique prose mapping in metadata. Escape reserved heading syntax in prose. Reject contradictory metadata, duplicate IDs and ambiguous lists. Round-trip multiline text, punctuation, Unicode, custom sections and hidden styles before freezing the grammar. This grammar was superseded by simple content Markdown. No persisted documents have been found.

**PDF library decision.**

| Candidate | How to evaluate it |
| --- | --- |
| [pypdf](https://github.com/py-pdf/pypdf) · BSD-3-Clause | Start with page objects, annotations, text visitors and font inspection. Measure failures on transformed coordinates and mixed column order. Reuse Phase 1 test experience. |
| [pdfplumber](https://github.com/jsvine/pdfplumber) · MIT | Character boxes, sizes, fonts and word grouping can improve heading and column detection. Measure the memory and time cost of detailed character processing and review pdfminer.six dependencies. |
| [PyMuPDF](https://github.com/pymupdf/PyMuPDF) · AGPL or commercial | Native extraction offers detailed blocks and spans. Exclude from the proposed proprietary distribution pending a compatible licensing decision. No local speed advantage has been measured. |

Use the same synthetic corpus and hardware to score normalized text recall, reading order, section precision and recall, link recovery, elapsed time and peak memory. Include rotated text, multiple columns, ligatures and inconsistent headings. Add pdfplumber to production only if measured recovery warrants its cost.

**Structured extraction** prioritizes editable facts. Let users compare source text and proposed sections, move lines, fix dates and links, resolve unmapped content, pick a template and preview the regenerated document. **Reconstruction** would infer approximate block geometry, type roles, spacing and dividers for a constrained layout model. Display substitutions and reflow side by side. Exact font recovery, original reading order and lossless reconstruction cannot be assumed. A persistent reconstruction model requires its own future decision and migration tests.

## 8. Interface behavior

| Surface | User action and system feedback |
| --- | --- |
| Dashboard | Empty state offers a blank resume. Recent documents show title, style and save time. Open, rename, duplicate or confirm deletion. Introduce Import when review is functional. |
| Content editor | Desktop has section navigation, structured form and preview. Mobile switches tabs without losing focus, edits or page position. Add, remove, reorder and hide sections. Provide keyboard moves alongside drag handles. Use repeating entry forms and a Markdown toolbar with source editing. |
| Gallery | Preview catalog thumbnails and capabilities. Apply a selection to the draft, refresh the PDF and allow cancellation. Warn about unsupported settings. |
| Design | Group density, paper, margins, type family, size, weight, style, alignment, color, leading, gaps, dividers, bullets and indentation. Select a role within a section to override it. Display inheritance, reset at each level and save reusable presets. |
| Fonts | Show registered faces, actual weights, coverage and fallback order. Validate private uploads before listing. Identify resumes affected by removal. |
| Viewer | Show current page and count, previous/next, zoom, fit page, fit width and full screen. Mark stale content and optional target overruns. Announce errors and retain the last good page. |
| Portability | Separate PDF download from editable configuration export. Show missing assets and mapping losses before confirmation. Imported drafts remain outside autosave until accepted. |

**Autosave.** Track dirty, saving, saved, failed and conflict states independently from rendering. Permit one write per resume in flight and coalesce later edits into the newest pending snapshot. Acknowledge only the generation actually written. On a lost response, refetch and compare before retrying. On a conflicting revision preserve the local draft and offer reload or save as a copy. Flush internal navigation and warn on unload while unsaved. A crashed tab can lose the unsaved interval. Durable browser draft storage would require a separate privacy decision.

The [existing boards](design/README.md) show the intended navigation. They use the prior branding and synthetic page drawings. Missing gallery, conflict, import review and font-error states need design review in their respective phases. Test focus order, labels, contrast, keyboard-only operation and mobile targets.

## 9. Development, deployment and recovery

- **Development.** Use uv to manage Python and the isolated backend environment, and pnpm to manage frontend packages. Commit exact direct pins plus uv.lock and pnpm-lock.yaml when each project exists. Use frozen installs in CI. Vite proxies relative API requests during hot reload. FastAPI runs independently for integration tests. A separate development data path protects production records.
- **Build.** Compile React with pnpm, including PDF.js worker assets. Resolve the Python runtime with uv against the target architecture and compatible Python ABI. Assemble a minimal Linux base with Pango, HarfBuzz, Fontconfig, FreeType and required shared libraries. Pin base digests, distro snapshot, native versions and font hashes. Copy runtime artifacts, vetted templates, fonts and notices. Exclude private data and build tools from the runtime payload. Test font resolution and a real render inside the final image.
- **Run.** The proposed source distribution uses `docker compose up -d --build`. A registry-only Compose definition uses `docker compose up -d` with a pinned release image. Publish one mapping `127.0.0.1:8080:8080`. Inside the container the server listens on the container interface. The host mapping enforces loopback access. Serve static files and API from one origin. Test that API errors never fall through to the SPA.
- **Distribution.** Build Linux AMD64 and ARM64 variants, run native smoke tests on each and publish a multi-platform index to an owner-approved registry such as private GHCR. Verify pull permissions and digest selection. Test Docker on Windows, macOS and Linux, including volume permissions and restart behavior. Network access may be needed for initial pulls and builds. A loaded image and local assets suffice for offline operation.
- **Recovery.** Stop writes by stopping the service, archive the whole named volume including database sidecars, fonts and uploads, record the image digest and verify archive checksums. Restore to a fresh volume, start the matching image, check SQLite integrity and foreign keys, verify asset hashes, then open and export a known resume. Test upgrades on a copy. Roll back using the saved image and pre-upgrade volume together. A live SQLite backup alone cannot capture simultaneous filesystem changes. [SQLite backup API](https://www.sqlite.org/backup.html)

## 10. Security, privacy and licensing

| Boundary | Proposed controls and verification |
| --- | --- |
| Local browser | Host allowlist, same-origin API, strict Origin checks for browser mutations and expensive actions, restrictive CORS and CSP, no third-party scripts, analytics, remote fonts or required cloud APIs. Test hostile origins and offline workflows. Local accounts with host access remain within the trust boundary. |
| Documents and uploads | Stream with byte limits, validate signatures and decoded structure, cap nesting, entries and decompression, reject path traversal, symlinks and active content. Use random storage keys. Parse untrusted PDFs and fonts with deadlines. Exercise malformed and oversized fixtures. |
| Render resources | Resolve only server-issued identifiers to approved immutable assets. Deny general file, network, redirect and data URL fetching. Validate links separately. Keep imported CSS inactive until validated. Test blocked local and remote references with a sentinel file and network observer. |
| Process isolation | Run non-root, minimize writable paths, restrict temporary storage and inherited descriptors, set container and job limits, and bound simultaneous jobs. A child process sharing the service UID is a termination boundary with limited security isolation. Keep uploaded executable templates disabled. Reassess OS sandboxing before allowing broader CSS or third-party templates. |
| Data lifecycle | Exclude personal files from Git, image contexts, fixtures, caches and logs. Return redacted validation errors and no-store responses. Remove temporary files on completion and startup recovery. Protect exported files and backups with host permissions. SQLite volume contents are not inherently encrypted. |
| Distribution | Keep original materials under reserved rights. Inventory direct, transitive, copied UI, native, font and template terms per release. Preserve applicable licenses and notices. Confirm recipient permissions and registry visibility before distributing. A reserved-rights statement alone cannot control independent implementations of the same idea. [GitHub licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) |

Local single-user use assumes a trusted machine. Public exposure requires a separate design covering authentication, authorization, transport security, tenant isolation and operational controls.

## 11. Proposed repository at distribution time

```text
README.md                         Product status and entry points
AGENTS.md                         Contributor constraints and test expectations
.gitignore, .dockerignore         Personal files, local state, secrets and build output
Dockerfile                        Frontend, Python and final runtime stages
compose.yaml                      Source-build single-service deployment
distribution/compose.yaml         Registry-only deployment
THIRD_PARTY_NOTICES.md            Shipped component notices and license locations
.github/workflows/                Tests and owner-controlled release builds
docs/
  architecture-review.md          This decision review
  architecture.md, research.md    Approved architecture once reconciled, research evidence
  decisions/                      Proposed and accepted ADRs with status
  design/                         Interaction notes and original mockups
  formats/                        Schema versions, migration and interchange examples
  operations/                     Install, upgrade, backup and recovery instructions
backend/
  pyproject.toml, uv.lock         Python requirements and locked graph
  src/vitacraft/
    main.py                       Application composition and static routes
    api/                          HTTP handlers, errors and request limits
    domain/                       Document types, validation and document migrations
    storage/                      SQLite repository, SQL migrations and asset lifecycle
    rendering/                    Style resolver, Markdown, fetch policy and PDF jobs
    templates/                    Trusted packages and validated catalog
    fonts/                        Font registry, bundled faces and license files
    imports/                      Format adapters, extraction and mapping reports
    exports/                      Portable serializers
  tests/
    unit/, integration/           Domain, API, persistence and security tests
    fixtures/, rendering/         Synthetic inputs, PDF assertions and approved baselines
frontend/
  package.json, pnpm-lock.yaml    Scripts, package manager and locked dependencies
  index.html, vite.config.ts      Browser entry point, dev proxy and asset build
  tsconfig.json                   Type checking
  src/
    app/                          Routes and application shell
    api/                          Generated contracts and transport
    components/ui/                Selected accessible UI primitives
    features/                     Dashboard, editor, gallery, preview, fonts and imports
    styles/                       Application tokens and Tailwind styles
  tests/                          Component and coordination tests
tests/e2e/                        Browser workflows with the real backend
tests/deployment/                 Image, persistence, migration and recovery smoke tests
```

Introduce each directory with its first deliverable. Keep runtime data under the mounted /data path outside the source tree. The local checkout folder and remote repository name can differ from the product name.

## 12. Independently testable roadmap

For every engineering phase, done includes passing its gate, updating affected documentation and ADRs, checking dependency notices and locks, and recording any unsupported environments. Each milestone can be evaluated without depending on a later UI or delivery phase.

| Phase and dependencies | Scope and deliverables | Acceptance criteria and testing strategy | Definition of done |
| --- | --- | --- | --- |
| 0 · Original brief, workspace and owner review | Research, architecture, design direction and decision register | Check proposal against the brief, inspect workspace, identify assumptions and unresolved evidence | Owner approves or revises the foundation and ADR status is recorded |
| 1 · Approved Phase 0, vetted Python/native stack and font files | Document schema v1 using Pydantic 2, render endpoint, safe Markdown, Classic package and synthetic fixtures | Unit and API tests, template validation, blocked fetches, timeout recovery, one-page and multipage fixture checks, links, fonts, metadata and visual baselines on both paper sizes | Clean environment reproduces reviewed PDFs and owner accepts readability |
| 2 · Phase 1 API and preview contract | SQLite CRUD, duplication, editor, sections, autosave and PDF.js export | Component tests for errors and out-of-order responses, API revision conflicts, restart persistence and browser create-edit-duplicate-export flow. Compare downloaded and previewed bytes for the same snapshot | A local user completes the workflow offline after setup and can reopen the saved result |
| 3 · Stable template contract and editor | Technical and Modern Minimal, gallery, density, presets, scoped styling, fonts and safe CSS controls | Switch all templates on identical content, compare content hashes, test cascade/reset, invalid fonts, missing glyphs and both paper sizes across densities | Three reviewed templates preserve content and show available settings accurately |
| 4 · Versioned model, review UI and parser isolation | JSON, JSON Resume, YAML, Markdown and text PDF import, editable review and portable export | Native round trips, malformed documents, alias limits, older versions, column order, correction and cancellation tests. Benchmark extractors on a common corpus | Confirmed imports persist, cancellation creates no resume, and mapping losses are visible |
| 5 · Passed application tests and distribution rights review | Multi-stage image, Compose variants, notices, backup and upgrade guides | Clean build and pull, offline runtime, loopback binding, non-root permissions, AMD64/ARM64 smoke tests, volume replacement and restore drill on supported platforms | Document tested platform matrix, reproduce restore and obtain owner authorization before publication |
| 6 · Separate feature approval | Select one enhancement, such as reconstruction, and define its data and security changes | For reconstruction, compare text, links and layout on fixed fixtures and test substitution warnings. Define equivalent gates per later feature | Each selected feature has its own accepted ADR, measured limits and regression tests |

## 13. Decision register and departures

| Status | Interpretation |
| --- | --- |
| Owner requirements | VitaCraft name, local-first single-user experience, mandatory WeasyPrint and actual PDF.js preview, conventional readable typography, three planned designs, portable content, Docker delivery, reserved rights and approval before implementation |
| Explicitly agreed architecture | No separate approval of the earlier ADR or implementation plan appears in the workspace or conversation. The owner’s explicit constraints remain binding. |
| Owner preferences adopted in proposal | React/TypeScript/Vite, shadcn/ui and Tailwind, FastAPI/Pydantic/Jinja, SQLite, uv, pnpm and one Compose application container |
| Independent proposals | Editor MVP at Phase 2, Source Sans 3 and A4 Standard as starting defaults, stable section IDs, JSON rows, conditional writes, in-memory preview reuse, process-per-job deadlines, packaged templates and private registry candidate |
| Assumptions to validate | Font coverage and subjective comfort, package compatibility, cold render latency, CPU and memory budgets, mobile usability, extraction accuracy, cross-architecture output and recipient licensing |
| Risks and trade-offs | Snapshot rendering consumes CPU on edits. Coalescing and cancellation reduce wasted work. SQLite favors short serialized writes. Local HTTP assumes a trusted machine. Template upgrades and missing fonts can change pagination, requiring explicit review. |

**Departures and unresolved details**

- The owner subsequently confirmed VitaCraft for all identifiers.
- The brief requests advanced CSS. Restricting supported declarations and initially shipping trusted templates only is a proposed scope limitation. Full arbitrary CSS or uploaded executable templates require a separately validated isolation model.
- The initial SVGs span future phases. Dashboard import, extra templates and configuration export appear before their implementation gates. The mockups cannot establish PDF quality or completed feature behavior.
- Earlier guidance suggested an online database backup as one option. For the whole application, the initial recovery procedure stops writes and captures files and database together.
- The reference files were unavailable. The owner’s reported preference informs the architecture. Direct visual comparison remains unverified.

**Open questions.** The immediate decision is whether to approve the proposed Phase 1 boundary and baseline. The following can be resolved before their affected milestones.

1. Which scripts and languages must the first font set cover? This affects glyph fixtures and fallback packaging before Phase 1 quality sign-off.
2. Is constrained advanced CSS sufficient for Phase 3, or does unrestricted local CSS merit a separate isolation design?
3. Which rights should invited users receive to run, modify or redistribute an image? Confirm the rights holder and distribution terms before releasing it.

## 14. Current workspace audit

The pre-review scan included hidden and ignored project files outside Git internals. Ten files were present. This review is the eleventh.

| Existing path | State |
| --- | --- |
| [README.md](../README.md) | Prior project name, reserved-rights statement and Phase 0 links |
| [AGENTS.md](../AGENTS.md) | Owner approval gate and development guidance |
| [docs/architecture.md](architecture.md) | Proposed document, template, storage and PDF design |
| [docs/research.md](research.md) | Reference analysis and provisional dependency snapshot |
| [docs/decisions/0001-local-weasyprint.md](decisions/0001-local-weasyprint.md) | Proposed ADR, awaiting approval |
| [docs/design/README.md](design/README.md) | Interaction notes and SVG limitations |
| [dashboard.svg](design/dashboard.svg), [editor-content.svg](design/editor-content.svg), [editor-design.svg](design/editor-design.svg), [mobile-preview.svg](design/mobile-preview.svg) | Four static mockups with synthetic example data and earlier branding |

Git reported an unborn main branch with untracked files and the origin/main tracking reference marked gone. That local observation does not establish remote existence or visibility. No application source, executable template, schema, test suite, dependency manifest, lockfile, virtual environment, node_modules, container definition, bundled font, database, ignore file or standalone license file was present. There is no evidence of project-local package installation. Global machine packages were outside this audit.

The current repository is consistent with a planning-only phase. Branding, the proposed package path, Markdown label and documentation status need reconciliation after the review. Add ignore rules before introducing personal references or application data. Previous Penpot connection attempts failed. The SVGs are the available design evidence. No application code was written, dependencies installed, runtime behavior tested or implementation phase started during this review.
