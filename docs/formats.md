# Portable resumes and review

Use **Import resume** on the dashboard. Compare source shows the original text file or extracted PDF text and detected link targets. Review notes flag uncertain mappings. Correct personal information, edit and reorder sections, choose a different section type with **Map section to**, and check the generated PDF. Design settings can be changed before saving. **Save as new** creates a separate local resume. Cancel discards the review. The editor disables resume autosave during review.

Use **Export file** in the editor for an editable file. Export PDF downloads the current WeasyPrint preview separately.

## Native JSON and YAML

The same v1 document carries the dashboard name, contact details, ordered sections, stable IDs, entries, hidden flags, template version, density, typography, layout, validated CSS and paper size. Hidden content is included. The file omits local row IDs, revisions, unrelated saved presets and font binaries. Install the same private font files before import to recover custom faces. Otherwise review the reported Liberation Sans substitutions. The original file remains intact.

Use UTF-8, a single object, unique field names and a numeric schemaVersion of 1. Older v1 files receive current defaults for missing optional fields. Unknown versions and unsupported fields fail validation. YAML requires ordinary mappings and lists without tags, anchors or aliases. Quote dates and strings like "yes" when editing YAML by hand. See the [synthetic JSON example](../backend/tests/fixtures/short.json).

## JSON Resume

Import standard JSON Resume through the same JSON picker. Basics maps to the candidate header and summary. Work, education, skills and projects become typed sections. Certificates, awards, publications, languages, volunteer work, interests and references use editable custom sections. Dates retain their supplied precision. Keywords and roles become description text. Unrecognized fields, images, profile metadata and extension objects may require manual copying from the source pane. Native JSON is the export format. [JSON Resume schema](https://jsonresume.org/schema)

## Markdown

Use a UTF-8 .md or .markdown file. For example,

```markdown
# Alex Morgan

Product Designer

Montréal · [Portfolio](https://example.com)

## Summary

I design **accessible** public services.

## Experience

### Designer · Example Studio

2022 – 2025

- Simplified application forms.
- Tested prototypes with *screen reader* users.

## Skills

Research, prototyping and accessibility
```

The first level-one heading supplies the name. The next nonempty line is the title. Further header lines become contact text. Level two starts a section. Common English headings map to built-in types. Other headings create custom sections. Level three starts an entry. Paragraphs supply text or descriptions. Single-line lists use a dash, star or plus and a space. A list directly under a section creates an untitled entry.

Markdown exports visible content only. It combines company with title and location with dates. It loses IDs, design settings, hidden sections, exact spacing and some entry boundaries. Missing header fields, wrapped bullets, nested lists and heading-like prose may need manual correction. Raw HTML is escaped during rendering.

## PDF

The importer uses pdfplumber word positions, font sizes and face names to suggest reading order, headings, dates and bullet grouping. Repeated horizontal gaps can indicate two columns. Check sidebars, right-aligned dates, running headers, split entries, ligatures and link placement. The source pane lists recognized link targets for manual reattachment. Original styling and exact geometry are not recovered. PDFs without readable text require OCR outside this phase.

Limits are 5 MB, 10 pages and 40,000 extracted characters for PDFs, 1 MB for text uploads, and 256 KB for a validated resume. Parsing runs locally in a short-lived process with a 15-second deadline.

## PDF reconstruction

Choose **Reconstruct PDF** on the dashboard and select a text PDF. The original and WeasyPrint output share a page number. Zoom independently to inspect small text. Review all pages, the exported link list and the mapping from PDF face names to bundled families. Choose a replacement for unmatched faces if needed. Changing the fallback regenerates the result and clears approval. Check the review box to enable **Export PDF**. Back discards the comparison. No library record or editable configuration is created.

Use unrotated Latin-script PDFs up to 5 MB, 1–10 pages, 40,000 characters total and readable text on every page. Each page dimension must be 144–1440 pt. Very dense pages, unusual origins, rotated text and sizes outside 3–96 pt may be rejected. Scans need OCR separately.

Expect approximations in spacing, font identity, decoration, color, glyphs and reading order. Fixed positions can cause overlap with wider replacements. Photos, backgrounds, complex paths, forms and internal navigation are omitted. Review links before sharing. A PDF with hidden or covered text may expose it in the reconstruction. Never rely on this tool for redaction.

## Education and skills

Set the section type in the content editor independently of the printed heading. Education uses the existing title, company, location and dates fields for degree, institution, location and graduation year or range. The optional grade field holds free text such as GPA or honors. JSON Resume education scores map to grade. Section notes print above the entries. Check for repeated imported text before keeping both.

Education prints the degree and right-aligned year above the university, location and grade. Older files with an Education layout setting still load. Older entries with combined institution and date text retain that text.

Skills supports headerless two-column rows with outer pipes. Use one row per line.

```md
| Languages | Python, SQL |
| Frameworks | Django, FastAPI |
```

The first column is bold. Inline Markdown works in either cell. Escape a literal pipe with a backslash. To add a heading and right-align the values, use this form.

```md
| Category | Skills |
| --- | ---: |
| Languages | Python, SQL |
```

Skills column alignment overrides Markdown when explicitly set to left or right. The setting is stored as skillAlign in presentation.sections. Use native JSON or YAML for full fidelity. Plain Markdown carries the rows but omits design overrides.

## Projects

Use **Project name** for the title and **Project type or organization** for context such as Personal Project or a client name. Dates and location are optional and share a line when both are present. Use **Project details** for supporting text such as a tech stack, methods, or materials, and **Highlights** for bullets.

Existing project descriptions appear in **Project details**. All templates give the details paragraph extra space before the highlights when both are present. Blank details take up no space. Long details wrap at the width of the template.

## Classic Professional experience

Use separate Job title, Dates, Company or organization, and Location fields. Classic puts the title and company on one line, with dates and location on a left-aligned line underneath. Older entries with combined text retain that text.
