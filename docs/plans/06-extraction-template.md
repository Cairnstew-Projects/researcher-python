# 06 — Extraction template scaffold

**Doc grounding:** §3 (extracting information from a research article — A.
Research Question, B. Answering the RQ, C. Methodology prompts).
**Status:** planned, not implemented. **Size:** S. **Depends on:** none.

## Value

`extract` returns PDF text and page-anchored quotes, but the method asks for
a structured per-article note sheet. Generating a Markdown scaffold with the
§3 questions and extracted quotes turns the readings into consistent notes for
the literature matrix. The answers stay human-owned.

## Scope

- A pure renderer for the extraction template.
- `extract --template` to write a note scaffold (`.notes.md` sidecar by
  default, or `--out`), optionally embedding `find_quotes` results and filling
  a bibliographic header from a saved result file/workspace record.
- No storing into `Paper.notes` (that remains the screening note field).

## Design

### New module `researcher_python/notes.py` (pure)

- `EXTRACTION_TEMPLATE`: ordered section/prompt definitions matching §3:
  - A1a topic, A1b motivation, A1c importance/advancement;
  - A2a current technology issues, A2b trends, A2c relevant developments;
  - A3a research question (may need inference);
  - B(a) likely project output and professional/social/ethical issues,
    B(b) professional responsibilities;
  - C(a) resources to create/evaluate, C(b) new skills, C(c) validation data.
- `render_extraction_template(source_label: str, paper: Paper | None = None,
  quotes: Sequence[dict] | None = None) -> str`:
  - Markdown header with title/DOI/authors/year/venue when a `Paper` is given,
    else the filename label;
  - each section heading with question prompts and blank answer space;
  - an "Extracted quotes (page-anchored)" appendix listing
    `- p. N — "snippet" (term)` when quotes are passed; never invent content.
  - deterministic output (no timestamps).

### Extract integration

- Extend `extract` CLI/parser: `--template`, `--out FILE`, `--force`,
  `--from-file FILE --id ID` (optional bibliographic header via the existing
  result loader/input-presentation helper; `--pdf FILE` may still carry
  quotes). `--template` without `--out` writes `<pdf-stem>.notes.md` next to
  the PDF; refuse to overwrite an existing file unless `--force`; print the
  written path to stderr and keep stdout clean.
- When both `--template` and `--quotes`/`--terms` are given, run the existing
  pure `quote_snippets`/`find_quotes` and pass results into the renderer.
- Library export `render_extraction_template`; add to `__init__.py` and
  `REQUIRED_EXPORTS`.
- MCP: add optional `template: bool = False` / `out_file` to `find_quotes`
  or `extract_text`? Keep phase 1 CLI/library; if MCP later, expose
  `extract_notes(path, out_file=None, terms=None)` in full profile only.
- README extract section + mapping §11.

## Tests

- Pure renderer: every prompt from §3 appears; optional metadata fields
  rendered; quotes with page numbers included; same inputs → identical bytes.
- CLI: fake/real fixture PDF (existing test fixture)` --template` writes
  sidecar, refuses overwrite, `--force` replaces, `--out` respected; no
  network; docs guard + export test.
- Verify stdout stays clean (notes written to file) and error message on
  missing PDF is the existing single-line style.

## Risks / decisions

- Don't let the scaffold become a generated report: it contains prompts and
  empty answer lines only, consistent with §9.2's GenAI rules.
- Sidecar naming must not clobber user files; default next to the PDF is
  predictable but `--out` is always available.
