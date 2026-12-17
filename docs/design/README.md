# VitaCraft design boards

These are SVG review boards prepared for import into the VitaCraft Penpot file. Each board is a separate SVG. Fonts can substitute on systems without Inter or Source Sans 3. Resume pages in the boards are synthetic design stand-ins. Phase 2 displays the actual WeasyPrint output through PDF.js.

| Board | Interaction |
| --- | --- |
| [Dashboard](dashboard.svg) | Open an existing resume or create one. Card actions include rename, duplicate and delete. Import and alternative templates appear as their phases ship. |
| [Editor — Content](editor-content.svg) | Navigate sections by keyboard or pointer. Reorder with drag handles or menu actions. Expand a role, edit structured fields and Markdown highlights, and see local save and preview status independently. |
| [Editor — Design](editor-design.svg) | Choose a template, paper size and density. Open grouped controls for advanced changes. Show the effective value and allow a local reset in each overridden control. |
| [Mobile — PDF preview](mobile-preview.svg) | Switch between editing and preview tabs while retaining form and document position. Provide the same export action and viewer navigation as desktop. |

Use warm white work surfaces, a soft green-gray viewer background and forest green actions. Keep PDF content on white and document type choices independent from the application UI. Use readable labels, visible keyboard focus, minimum 44 px mobile interaction targets in implementation, and accessible labels for icon-only actions. The boards show representative states across the roadmap.

On first use, keep the dashboard action prominent and give the editor a blank draft with personal information selected. During autosave, display Saving… and Saved locally. On failure, preserve text and show the retry action by the save state. During a PDF render keep the current page in view and show Updating preview…. On render failure, display the issue and retain the last successful PDF with its status. When changing a template, keep the document populated and regenerate the preview at its current zoom. If the page count drops, clamp the displayed page to the new range.
