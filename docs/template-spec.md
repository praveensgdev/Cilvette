# Template contract v1

Trusted packages contain manifest metadata, version, supported sections and settings, attribution, default tokens, Jinja entry and print stylesheet. Register by validated ID and version. Generate thumbnails from approved synthetic PDFs for the gallery phase.

Resolve defaults, density, global overrides and stable section ID overrides in order. A reset removes the relevant override. Changing templates preserves the content and dormant settings. Accept only registered fonts and typed style values. Never load user templates or arbitrary resource paths.

## Package conventions

Add a directory beneath backend/vitacraft/templates whose name matches its lowercase hyphenated ID. Provide manifest.json with title, version and contract 1, license, author, capabilities, defaults, layout and three density maps. Supply resume.html.j2 and print.css. The shared base.j2 and base.css implement chronological sections. Packages may override the header or the content block and use the shared section macro to preserve structured fields and style overrides. Docker generates thumbnail.png from the synthetic short fixture. Add a rendering case for a new template and rebuild the image.

Packages can also override the scoped section content block and pass a work heading macro to the shared section renderer. The macro receives the existing entry. Preserve the typography selectors for role, date, company and location when changing their layout.

The Design panel supports element font, point size, weight, style, text case, letter spacing, alignment and color. Letter spacing accepts 0–3.9 pt. As typed explicitly disables case transformation. Resetting either field removes the override. A section then inherits the document-wide override if present, and otherwise uses the template stylesheet. The advanced CSS editor accepts h1, h2, h3, p, li, .role, .date and .contact with semicolon-terminated declarations. For example, `h2 { letter-spacing: 1pt; text-transform: uppercase; }`.
