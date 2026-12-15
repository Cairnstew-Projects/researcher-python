# 03 — Vocabulary mining from the reading

**Doc grounding:** §2 (refined keywords are mined from reading; stop at
saturation), §10 round 2 (*"the titles of what a field cites are the field's
own vocabulary"*).
**Status:** planned, not implemented. **Size:** M. **Depends on:** none
(04 reuses its output).

## Value

The loop's "Refine keywords" arrow is currently manual. A vocabulary report
turns the core set and its citation neighbourhood into ranked candidate terms,
distinguishing terms already in the query from genuinely new vocabulary.

## Scope

- Pure term mining from supplied `Paper` records (no network).
- A report command/API that reads a saved result file or workspace, selects
  papers (default `core`, optionally `core,general`), and optionally expands
  through references of the selected set.
- Deterministic ranking and output (table/json/markdown), read-only.

## Design

### New module `researcher_python/vocabulary.py` (pure)

- `mine_vocabulary(papers, query="", *, additional=(), top=30, max_ngram=2)
  -> VocabularyReport`.
- Extract tokens/phrases from titles and abstracts (titles weighted higher),
  reusing the stopword handling in `relevance.py` (factor shared stopwords
  into a small helper rather than duplicating the list; extend with Q&A
  openers as in the web-citation key rule).
- Candidate term: 1–2 word lowercased phrase; compute `count` (occurrences),
  `papers` (document frequency), `title_count`, and a simple explainable
  `score` (e.g. `(title_count*2 + abstract_count) * paper_coverage`).
- Exclude pure numbers and terms contained in a stronger longer phrase if
  noise; mark `in_query` if folded term occurs in the query terms. Return
  `novel` and `known` lists or a flag per term, sorted by
  `(-score, -count, term)` deterministically.
- `VocabularyReport` dataclass with `to_dict()` and `to_markdown()`.

### Selection / references wrapper

- New `workspace`/command helper loads papers from a `--from-file` result
  set, identifiers/query (existing input-resolution helpers in
  `cli/commands.py`), or `--workspace DIR`.
- `--label core` (default; repeatable; `--all` alternative) selects papers.
- `--references` fetches `citation.references` for the selected papers via
  existing citation plumbing (configurable source, per-source errors reported,
  merged/deduped); this is the only network step and is skipped in offline
  tests by monkeypatching/using `--from-file` only.

### CLI and MCP

- Top-level `vocabulary` subcommand (same shape as `matrix`/`synthesis`):
  `vocabulary [IDENTIFIERS...] [--query TEXT] [--from-file FILE]
  [--workspace DIR] [--label core] [--references] [--top 30]
  [--format table|json|markdown] [--out FILE]`.
- MCP: extend `report(kind="vocabulary", ...)` in full profile (keeps the tool
  count stable; lite profile may omit or accept it if trivial). Inputs:
  `from_file` / `workspace` / `query`, `label`, `references`, `top`.
- README subcommands table + docs mapping §11 mention vocabulary.

## Tests

- Pure fixture with known titles/abstracts: expected terms ranked, phrases,
  stopwords removed, query terms flagged, deterministic order across input
  orders (sort inputs by primary id or accept iterable order? define: sort
  papers canonically before scoring for determinism).
- Title weighting and coverage scoring; empty input returns empty report;
  Unicode/diacritic folding consistent with `relevance`.
- CLI: `--from-file` fixture, format outputs, `--label` selection; no network.
- `--references` path tested with a fake citation source/patched
  `citation.references` and an error-isolation assertion.
- MCP report extension; docs guard.

## Risks / decisions

- Phrase extraction without an NLP dependency will be heuristic; keep scoring
  simple/explainable and document it, do not over-claim relevance.
- `--references` can be many requests; reuse `citation` caps/retries and report
  truncation/errors rather than silently dropping references.
