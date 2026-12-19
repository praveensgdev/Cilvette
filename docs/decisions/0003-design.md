# ADR 0003 — Reusable design settings

Phase 3 implementation, pending owner review.

Section IDs belong to each resume. To reuse an override across resumes, save it by section kind and occurrence within that kind. On application, bind matching slots to the destination IDs and skip missing slots. Users should check the order of repeated custom sections. Applying a preset copies values. Presets use unique names and contain no resume text.

Each uploaded static face has an independent ID. The initial registry rejects variable font uploads, restricted embedding, bitmap-only embedding, disallowed subsetting and missing basic Latin coverage. The registry includes Latin Modern Roman, Lato and Open Sans from pinned Debian packages. Liberation Sans remains the default. Uploads and presets persist locally. Deletion of these assets requires reference management and is outside this first version.

The advanced editor allows only validated text transforms, decoration and bounded letter spacing. Arbitrary CSS, remote resources and uploaded Jinja packages are excluded. The backend validates settings on preview, save and preset creation.

Typography exposes text case and bounded letter spacing as typed element settings. A reset removes the value from the selected scope. Template defaults stay in print CSS, and a section can inherit a document-wide override.

Navy Sidebar derives column placement at render time from the existing section kinds. A second Skills section can carry a label such as Languages. The template sets light text defaults for the navy column. Existing typography overrides still apply when changing templates.

Projects maps the details input to the existing entry description. The shared print template adds spacing before the details and before any following highlights. Details use the existing body typography controls.

Entry gap is a document-wide design override, independent of section gap. When unset, regular entries keep their template spacing and adjacent structured degrees keep their tighter spacing.

Technical Profile is a separate template package. It reuses the Technical page header and the shared section renderer, supplies a two-row Experience heading, and sets its own density and bullet defaults.
