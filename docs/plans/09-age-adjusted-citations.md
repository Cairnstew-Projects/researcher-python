# 09 — Age-adjusted citation sort and filter

**Doc grounding:** §10 round 2 (`citations / age^0.9` plus a separate topic
gate; citation counts are age-dependent), §1.4 Google Scholar caution.
**Status:** planned, not implemented. **Size:** S. **Depends on:** none.

## Value

Sorting/filtering by raw citation count rewards old papers. The matrix already
shows `citations_per_year`, but search cannot sort or filter by it. Expose the
age-adjusted metric consistently from one helper.

## Scope

- One pure helper used by matrix and search/sort.
- New sort mode `age-adjusted` and filter `min_citations_per_year`.
- Explicit `as_of` year so results are reproducible and recorded in the
  workspace log.
- Unknown `citation_count` or `year` sorts last and is **kept** by the filter
  (same unknown-is-not-evidence rule as year filters, D23), reported in the
  result's dropped/hint accounting if needed.

## Design

### `models.py`

- Add `citations_per_year(paper, *, as_of: int | None = None) -> float | None`:
  `None` if citation_count is None or year is missing; `age = max(1,
  (as_of or date.today().year) - paper.year)`; return
  `citation_count / (age ** 0.9)` (document the exponent constant
  `AGE_EXPONENT = 0.9`). Using the formula from §10 rather than plain /age.
- `SORT_MODES` gains `"age-adjusted"`; update `sort_papers(papers, mode,
  *, as_of=None)` ordering: value desc, `None` last, canonical tiebreak
  identical to existing modes (D11).
- `matrix._citations_per_year` imports the helper (passes an optional
  `as_of` so tests can fix it); output column unchanged in default behaviour.

### Pipeline / workspace / CLI / MCP

- `pipeline.search`: add `min_citations_per_year: float | None = None` and
  `as_of: int | None = None`; apply filter after merge beside `min_citations`
  (count dropped records in `dropped`, report the applied floors/tops in the
  result hint like existing floors). Validate positive threshold, plausible
  year via the same check as `SearchFilters`.
- `Workspace.search`/`SearchParams`/log entry record `min_citations_per_year`
  and `as_of` (resolved value written into the log so a replay is explicit;
  old logs default to None).
- CLI `search`: `--min-citations-per-year FLOAT`, `--as-of YEAR` (also
  applies to `--sort age-adjusted`); `--sort` choices updated.
- MCP `search_papers`: add `min_citations_per_year`, `as_of`; update
  `sort` description/choices.
- README sort/floor doc + mapping §11.

## Tests

- Pure helper: fixed `as_of` values (age 1, older, future year clamped to 1),
  missing citation/year → None, exponent formula pinned.
- Sort test: fixed `as_of` ordering, None last, tiebreak stable/canonical.
- Filter test: threshold applied post-merge, unknown kept, dropped count and
  hint reported; validation errors.
- Matrix regression: same numbers as before for a fixed `as_of`.
- Workspace log round-trip and legacy default; CLI/MCP flags; docs guard.

## Risks / decisions

- Default `as_of` is the current year, which makes cross-year output drift;
  any caller relying on reproducibility passes `--as-of`. Document this
  explicitly (same tension D11 resolves by claiming local determinism).
- Keep `age-adjusted` sorting topical-relevance separate: no implicit topic
  gate here; callers combine with `min_score`/`top_ratio`.
