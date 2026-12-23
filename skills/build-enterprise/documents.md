# Document deliverables: reports, slides, spreadsheets

## Formats
The reality check reports which of these run: python with `python-docx`, `openpyxl`, `python-pptx`; `pandoc`; LibreOffice (headless conversion to PDF and to images). Missing ones go on the install list (owner's yes by name). Fallback while waiting: Markdown plus HTML, converted later. Ask the owner the target format only if it is unclear; default .docx (or PDF), .xlsx, .pptx.

## Research to build, through files
`lean-researcher` has web and Write but no shell; `lean-builder` has shell but no web. They meet only through files:
- The researcher writes `research/digest-<topic>.md`: a claim table (claim id, statement, number, unit, source URL, publisher, date of data, access date, short quote) and saves the key passages of each source as text in `research/sources/<id>.md`. It cannot download binaries: if a PDF or dataset must be processed, it records the direct URL and the builder's brief lists it as an approved fetch, or the head asks the owner.
- Builders read only the digest and the source texts, cite claim ids, and never browse. A missing fact goes to `research/questions.md`; the next research round answers it.
- Numbers flow one way: digest, then the model (spreadsheet), which writes `model/numbers.json` of every figure it computes; report and deck read figures from that file, so all three agree.

## Long prose
A contract outline (`contracts/report-outline.md`: sections, page or word budget each, which claim ids each uses) and a style sheet (voice, terms, units, number format, citation format). One writer per section group, each under about 15 rounds; then one `opus` editor pass for voice and joins. About 400 words per page with figures is a fair planning figure for "N pages".

## Checks
- A `lean-judge` citation check: every number has a claim id, every claim id exists in the digest; a researcher re-fetches a sample of 10 claims.
- Look at rendered pages and slides as images (convert to PDF, then to PNG) before the content gate: layout faults do not show in source files. Chart or table alternatives are compared side by side, like any other look.
- The spreadsheet opens, recalculates and has no broken references; inputs trace to claim ids.
