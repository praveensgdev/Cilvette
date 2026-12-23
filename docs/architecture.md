# Cilvette architecture

The owner approved the [architecture review](architecture-review.md) subject to [ADR 0002](decisions/0002-rendering-gate.md). The [roadmap](roadmap.md) controls scope.

A validated JSON snapshot feeds style resolution, safe Markdown, trusted Jinja and paged CSS. WeasyPrint produces the only PDF. The CLI runs in a bounded Linux container for Phase 1. The FastAPI service launches bounded render jobs and serves static React assets. PDF.js displays returned bytes. Export reuses the current preview bytes.

The editor uses TypeScript, Vite, pnpm, Tailwind and shadcn/ui. Separate revision-conditional SQLite autosaves from generation-tagged preview requests. Ignore obsolete results and retain the last good preview on failure. Ship one image and one application container with a named data volume. See the review for service boundaries and diagrams.

## Phase 2 implementation

The React app uses Vite, Tailwind and a Radix dialog primitive for import review. FastAPI serves static files and localhost API calls. The browser creates a UUID and PUTs the full snapshot with If-Match 0 for creation and the last saved revision thereafter. The SQLite adapter atomically checks revisions and accepts identical retries. Duplication creates a separate snapshot. The mounted /data volume holds SQLite. The current workflow discards uploaded PDF bytes after extracting text.

The FastAPI routes validate requests and translate storage results into HTTP responses. `cilvette.storage` owns the SQLite connection, schema version, revision-conditional resume writes and preset queries. Import, export and rendering use their existing modules inside the same app container. The storage module accepts serialized snapshots and has no dependency on templates, rendering or FastAPI.

Autosave runs after 500 ms idle and serializes pending changes. Preview requests start after 450 ms idle, abort superseded fetches and cancel obsolete PDF.js paints. Each accepted blob is tied to its source draft. Export is disabled while the draft is dirty or its preview is pending. The viewer paints pages to canvas. Selectable text and hyperlinks are in the exported PDF.

The pinned frontend graph is in frontend/pnpm-lock.yaml. React, Vite, Tailwind and Radix use MIT licenses, Lucide uses ISC with inherited icon notices, and PDF.js and TypeScript use Apache-2.0. FastAPI and HTTPX use MIT, Uvicorn uses BSD-3-Clause. Retain full upstream notices in the release audit.

## Phase 3 design system

The [template contract](template-spec.md) defines package discovery and rendering. GET /api/design supplies template metadata, registered fonts and named presets. Existing schema v1 documents receive missing defaults on read. Optional company and location fields let authors style these independently. Legacy combined titles and dates stay intact.

The editor stores per-resume settings with the same revision as content. Named presets store presentation and paper settings in SQLite. Uploads pass through the bounded job process and are stored by digest under /data/fonts. The renderer verifies the digest and serves only the faces selected for that job through an internal URL mapping. See [ADR 0003](decisions/0003-design.md).

Fontconfig registers Latin Modern Roman, Lato and Open Sans from pinned Debian packages. The same backend catalog supplies the editor’s font choices and validates saved settings. See the [distribution inventory](../THIRD_PARTY_NOTICES.md) for notices.

Text case and letter spacing are optional typography overrides. Resetting a field removes its CSS declaration at that scope so the renderer can use the inherited setting or template stylesheet.

Entry gap is an optional document-wide layout override in points. The renderer exposes it to the shared and template-specific adjacent-entry rules through a CSS custom property. Section headings continue to use their own gap setting.

## Phase 4 portability

POST /api/import/{kind} accepts a raw file, dispatches the selected adapter in the bounded job process and returns an uncommitted v1 document, warning list and review source. The frontend keeps these in memory, disables autosave and reuses the structured editor, Design panel and preview. Confirmation uses the same UUID across retries and the existing revision-zero creation contract. POST /api/export/{kind} serializes a validated snapshot directly. See [interchange formats](formats.md) and [ADR 0004](decisions/0004-portability.md).

## Phase 5 deployment

The source and packaged Compose files use the same non-root app, read-only filesystem, loopback binding, memory and process limits and writable temporary filesystem. GET /api/health checks both database tables without returning personal data. The first connection establishes database version 1 separately from document versions. See [ADR 0005](decisions/0005-distribution.md) and [operations](operations.md).

## Phase 6 reconstruction

POST /api/reconstruct accepts raw PDF bytes and a bundled fallback family. The bounded job returns a base64 WeasyPrint PDF, family mappings, bundled choices, link targets and review warnings. PDF.js renders both files and the browser exports the same reconstructed bytes. No database or resume schema change is needed. See [ADR 0006](decisions/0006-reconstruction.md).

## Section-specific formatting

The content editor maps academic labels onto the existing entry fields with an optional grade. Templates share the section, education and skills macros in sections.j2. Skills alignment is a section presentation setting. Education uses the structured fields. Skills pipe rows use the existing safe inline Markdown renderer for each cell. See [section formats](formats.md#education-and-skills).

Projects uses project-specific labels for the shared entry fields. Project details uses the existing description value, so saved and imported entries and native exports retain the same data. The shared template adds spacing around the details paragraph only when it has content.

Classic Professional uses the shared work heading layout with the title and employer together, followed by dates and location. Its template renders the existing experience fields directly.

Technical Profile supplies its own work heading to the shared section renderer. It renders role and dates on the first row and company and location on the second, using the existing content fields and typography roles. The density manifest sets the default section spacing, and package CSS sets the bullet spacing.

Navy Sidebar overrides the page content block and distributes the visible sections by kind. Contact, Education and Skills flow in the left grid track and the remaining sections flow in the right track. Each track preserves its section order. The stylesheet sets the sidebar background on each page and places structured education dates beneath the degree title.

## Cilvette compatibility

Cilvette preserves SQLite schema version 1, resume document formats, template IDs and private font identifiers. Both Compose files use project `cilvette`, container `cilvette-app`, network `cilvette-network` and default volume `cilvette-data` independently of the checkout directory. Set `CILVETTE_VOLUME` to select a Docker volume or `CILVETTE_DATA` to select a native data directory. Reload the editor after upgrading so write requests send `X-Cilvette`.
