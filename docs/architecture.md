# VitaCraft architecture

The owner approved the [architecture review](architecture-review.md) subject to [ADR 0002](decisions/0002-rendering-gate.md). The [roadmap](roadmap.md) controls scope.

A validated JSON snapshot feeds style resolution, safe Markdown, trusted Jinja and paged CSS. WeasyPrint produces the only PDF. The CLI runs in a bounded Linux container for Phase 1. The later FastAPI service will launch bounded render jobs and serve static React assets. PDF.js displays returned bytes. Export reuses the current preview bytes.

The editor uses TypeScript, Vite, pnpm, Tailwind and shadcn/ui. Separate revision-conditional SQLite autosaves from generation-tagged preview requests. Ignore obsolete results and retain the last good preview on failure. Ship one image and one application container with a named data volume. See the review for service boundaries and diagrams.
