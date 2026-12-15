# 05 — Reference verification

**Doc grounding:** §9.2 (*"sources located with GenAI assistance must be
independently verified"*), §1.5 (credibility/suitability; reference list
composition).
**Status:** planned, not implemented. **Size:** M. **Depends on:** none.

## Value

A reference list can contain hallucinated, stale or mis-metadata'd entries.
Add a command that resolves each reference (from identifiers, a results file,
or a BibTeX file) against the sources and reports verified / mismatch /
not-found / source-error.

## Scope

- Offline testable comparison logic and a network resolution wrapper.
- Minimal BibTeX reader for the shape this package generates
  (`format.render_bibtex`); JSON/result-file input; explicit identifier list.
- CLI report (table/json/markdown), optional non-zero exit on unverified.
- Library export + MCP tool in a later slice if the tool budget allows.

## Design

### New module `researcher_python/verify.py`

- `Reference` dataclass: `key`, `doi`, `arxiv_id`, `pmid`, `title`, `year`,
  `authors`, `venue`, `raw`.
- `parse_bibtex(text) -> list[Reference]`: minimal brace-aware parser handling
  `@type{key, field = {value} | "value" | bare, ...}`, nested braces in
  titles, `and` author split, common field aliases (`journal`/`booktitle` for
  venue, `date` fallback for year). No new dependency; tests pin robustness on
  generated and hand-edited entries.
- `load_references(path)`: `.bib` → BibTeX; `.json`/`.jsonl` → existing result
  loader (`Paper` → `Reference`); else error naming supported forms.
- `compare_reference(ref, paper) -> list[Mismatch]`:
  - DOI compare via existing `normalize_doi` (case-insensitive, D3);
  - title compare on `normalize_title` token overlap / `difflib.SequenceMatcher`
    ratio ≥ 0.85;
  - year exact when both known;
  - first-author surname folded equality when both present.
  - statuses: `verified`, `metadata-mismatch`, `not-found`, `unverifiable`
    (no id and no usable title), `source-error` (all requested sources failed
    — distinct from not-found so a throttle is not a false accusation).
- `resolve_reference(ref, settings, sources=None) -> Paper | None`: DOI / arXiv
  / PMID / ISBN via `pipeline.get`; otherwise `pipeline.search(ref.title,
  filters=SearchFilters(field="title"), max_results=5)` and pick the best
  title-similarity match above the threshold. Per-source failure is reported
  in the outcome, never swallowed.
- `verify_references(refs, settings=None, sources=None) -> VerificationReport`
  (dataclass with `results` list, `summary` counts, `to_dict()`), deterministic
  order preserved from input.

### CLI / MCP

- CLI `verify [IDENTIFIERS...] [--from-file FILE] [--source NAME] [--format
  table|json|markdown] [--out FILE] [--fail-on mismatch|unverified|none]`.
  Default `--fail-on none` returns 0; failure mode maps to exit 1 via the
  existing error convention. Validate at least one input; identifiers are
  wrapped as `Reference` with key=id and DOI/arXiv/PMID detected by `ids.py`.
- Library export `verify_references`, `parse_bibtex`, `VerificationReport` in
  `__init__.py` and `tests/test_docs.py` `REQUIRED_EXPORTS`.
- MCP: phase 2 — add `verify` to the full (and likely lite) profile only after
  checking the 20 KB tool-list budget; update `TOOLS`/`LITE_TOOLS` tests.
- README subcommands table + docs mapping §11.

## Tests

- `tests/test_verify.py` pure parser tests: quoted/unquoted values, nested
  braces, trailing comma, `and` authors, missing year, malformed entry raises
  a clear error.
- Comparison tests: exact match; title punctuation/case difference;
  year/author/DOI mismatch; DOI case-insensitive; unverifiable empty ref.
- Resolution tests with patched `pipeline.get`/`pipeline.search`: identifier
  path, title search path, all-sources-failed → `source-error`, no match →
  `not-found`.
- CLI: `--from-file` with fixture bib/json, exit codes for `--fail-on`,
  docs guard, `__all__` test.

## Risks / decisions

- Do not auto-correct metadata silently; report mismatches and let the author
  decide (same human-owned principle as screening).
- Title-search verification costs a request per reference; document and keep
  it opt-in for entries without identifiers; batch where possible later.
