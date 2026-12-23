# Cilvette project guidance

- Phases 5 and 6 are approved for source control and implemented. Work through approved phases in order. Obtain separate owner approval before publishing distribution images.
- Use WeasyPrint for PDF generation. Display its output with PDF.js. Keep templates native to HTML, CSS and Jinja2.
- Keep structured resume content independent of template selection, design overrides and PDF settings.
- Use synthetic fixtures. Keep personal resumes, source references, local data, Docker backups and custom fonts outside version control.
- Preserve the first-party reserved-rights posture. Record third-party license and notice obligations in the distribution inventory.
- Pin dependencies and commit lockfiles when their projects are introduced. Verify PDF output and record known limits before marking rendering work complete.
- Update the README, architecture and relevant decision records when implementation changes them.
