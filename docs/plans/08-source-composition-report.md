# 08 — Source composition report

**Doc grounding:** §1.5 (evaluate credibility/suitability; track source-type
composition), §7.3 (bibliography composition by source type).
**Status:** planned, not implemented. **Size:** S. **Depends on:** none.

## Value

The method asks for a running count of the bibliography's composition
(journals, conferences, books, trade, forums, other) plus distribution across
venues/years. The extractors exist in `matrix.py`; expose them as a summary
report so a thin or skewed search is visible before write-up.

## Scope

- Pure composition counts from a set of `Paper` records: work-type category,
  canonical work type, venue, year, open-access status, screening label.
- CLI `summary --by ...` extension (default output unchanged) and library
  export; MCP `report(kind="screening", breakdown=...)` or a `composition` key.
- No new dependency, read-only.

## Design

### `work_types.py` + `matrix.py`

- Add `BIBLIOGRAPHY_SOURCE_TYPES`: canonical work types → the doc's six
  categories (`journal`, `conference`, `book`, `trade`, `forum`, `other`);
  unknown/empty → `other`. Unit-test the mapping table.
- `composition_report(papers, *, by=("category","venue","year"), top=10)
  -> dict`: for each dimension return `{value: {"count": n, "pct": rounded}}`
  plus totals; deterministic ordering (count desc, key asc), unknown bucket
  labelled `unknown`; safe on empty input (zero total, no division error).
  Reuse `matrix._normalise_venue`/`_type_key` (promote to public helpers if
  needed) so folding matches matrix columns.
- Venue dimension caps at `top` plus `other` bucket (with raw distinct count);
  year ordered numerically with `unknown` last.

### CLI / MCP

- Extend `summary`: `--by category,type,venue,year,access,label` repeatable,
  `--top N`, `--format table|json|markdown`. Without `--by`, existing screening
  counts output is byte-compatible.
- MCP: extend `_tool_screening_summary`/`report(kind="screening")` with
  optional `by: list[str]` and `top`; return `composition` alongside counts.
  Tool count unchanged.
- Handoff optional: include `composition.md` later only if requested (keep
  schema untouched in this plan).
- README `summary` table/examples + mapping §11.

## Tests

- `tests/test_composition.py`: counts and pcts sum to total across dimensions,
  unknown work type/year/venue buckets, venue folding combines case variants,
  top-N + other bucket, empty input, deterministic order.
- Mapping test for `BIBLIOGRAPHY_SOURCE_TYPES` covering all canonical types
  and unknown.
- CLI: default summary unchanged (snapshot/fixture), `--by` table/json/markdown;
  MCP extension; docs guard.

## Risks / decisions

- Percentages are rounded for display; keep counts exact in JSON so a report
  can be audited. Decide rounding (one decimal) in the implementation and test.
- Work-type-to-category is a pragmatic mapping, especially for grey
  literature; state it in the README, do not hide unknown as a guessed type.
