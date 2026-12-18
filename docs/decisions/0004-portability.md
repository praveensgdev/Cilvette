# ADR 0004 — Import review and portable documents

Phase 4 implementation, pending owner review.

Use the existing editor for corrections and PDF preview. The import endpoint has no persistence step. Store the document only when the user confirms. Native JSON and YAML encode the same model. Markdown is a visible content projection. JSON Resume uses a separate inbound mapping. Continue using pdfplumber for coordinate and font information. Group words into rows, detect persistent column gutters, and compare likely headings against common English labels and median type size.

A new private font installation with identical bytes recovers the same digest. Substitutions appear in review when a face is unavailable. File exports exclude binaries. Unknown native versions fail explicitly.

PyYAML 6.0.5 is MIT licensed. Use a restricted SafeLoader and reject aliases, tags, duplicate keys and excessive nesting. [PyYAML upstream](https://pypi.org/project/PyYAML/6.0.5/)
