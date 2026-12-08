# LinkedIn closing invitation review — issue #20

Reviewed 2026-12-08. The English Deck source adds two text boxes to slide 32;
the French wording comes from `translations/fr/deck.json`. No original shape,
QR destination, note, or archival fixture was edited. The title still opens its
localized Attendee page; the closing QR still opens its localized Walkthrough.

## PDF provenance and limitation

Microsoft PowerPoint is unavailable on this Mac (not installed in `/Applications`,
not in the native app inventory, and cannot be selected by the computer-use API).
These PDFs are **not new native PowerPoint exports**. With the integration
maintainer's explicit approval, the existing PowerPoint PDFs from commit
`2d96a87` received an additive vector-text overlay on the closing page only.
The normal `scripts/export-pdfs.py` command is unchanged and remains the preferred
workflow for subsequent edits. A future native export replaces these incremental
outputs normally.

The overlay reads the two LinkedIn text boxes from each language's real built
PPTX. Coordinates convert at 72 points/inch; font and size are Arial 20 pt for
the invitation, Arial 18 pt for the address, with explicit navy `#10233F`.
Both boxes have zero insets. The baseline offset uses the existing native
PowerPoint-rendered Arial pitch (18.9599609375 pt for a 20 pt run). Text is
inserted using the repository-pinned PyMuPDF 2.2; the name and readable address each receive a URI link to
`https://www.linkedin.com/in/castonguay-evans-a1a2b6/`.

Arial comes from `/System/Library/Fonts/Supplemental/Arial.ttf`. FontTools 4.69.1 removed
only duplicate Unicode cmap entries U+00A0 and U+00AD from the embedded copy,
retaining glyph outlines/metrics. This prevents PDF text extraction from returning
nonbreaking spaces or soft hyphens in the displayed address. Original text and
fonts remain untouched. The PDF subject states this incremental provenance;
keywords record the verified current source fingerprint using the existing build
mechanism. `report.json` records base/result hashes, fingerprints and coordinates.

## Evidence

- Initial generated-Deck test failed because both invitations were absent, then
  passed after the minimal source/translation additions.
- Initial PDF output test failed because changed sources made the PDFs stale.
  It passes after the verified overlay, checking the full and light downloads'
  readable invitation/address and two exact profile URI annotations per closing.
- All first 31 pages render pixel-identically to each language's original PDF.
  The closing renders identically outside y=425–505 pt, encompassing only the
  new text. Original content streams were retained with incremental PDF saves.
- `closing-en.png` and `closing-fr.png` are the actual resulting closing pages,
  rendered at 1548×864 with PyMuPDF. Both were visually inspected: no clipping,
  wrapping, overlap, or QR encroachment; comfortable whitespace above the thanks.
  Invitation baseline is 450.96 pt; address baseline is 486.50 pt. French is the
  longer invitation and ends at x=736.26 pt, inside the 964.8 pt box edge.
- Existing QR tests decode the title and closing in both PPTX/PDF languages.
  Existing stale-source tests still reject a later source edit; freshness checks
  are not bypassed. Both PPTX link targets were inspected at the built Deck seam.

Native PowerPoint rendering of the newly added PPTX boxes could not be inspected.
The PDFs match their coordinates, font metrics, wording, and link destinations;
this limitation must remain explicit when reporting validation. No publication,
release, deployment, or live profile change was performed.

Validation after merging integration tip `8b6e748`: 26 generated-Deck, QR and
PDF tests passed. The French translation check reported zero missing or stale
strings in both Translation files. The earlier broader relevant run also passed
all 32 tests including translation behavior. `git diff --check` is clean; PDF
files are explicitly marked binary in `.gitattributes`.
Full default suite: 117 passed, 1 native-PowerPoint test deselected (133.62 s).
This broad run began before the integration merge; the 26 relevant tests above
were explicitly rerun after the merge. Only PyMuPDF SWIG deprecation warnings.
