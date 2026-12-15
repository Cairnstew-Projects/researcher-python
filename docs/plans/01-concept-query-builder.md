# 01 — Concept-group query builder

**Doc grounding:** §1.2 (topic → concepts → alternative terms; synonyms `OR`,
concepts `AND`), §1.3 (field match control), §10 rounds 2–3.
**Status:** planned, not implemented. **Size:** L. **Depends on:** none.

## Value

`search` takes one free-text string. Synonyms and boolean structure must be
assembled by hand, so the exact strategy is not recorded and cannot be replayed.
A query plan makes the concept vocabulary explicit, compiles it per source, and
writes the expansion into the workspace log.

## Scope

- Declarative query plan: `concepts`, each a list of alternative terms, loaded
  from JSON or repeated CLI flags.
- Deterministic expansion: push a boolean string to boolean-capable adapters;
  fan out variant queries and union-merge where the API is plain free-text.
- Persist the plan and per-variant hits in the workspace log/result envelope.
- Score relevance against the flattened concept terms, not the literal `OR`
  string.

## Non-goals

No thesaurus/synonym database; no new search service; default free-text
`search` behaviour is unchanged when no plan is given.

## Design

### New module `researcher_python/query.py` (pure)

- `Concept(texts: tuple[str, ...])` (trimmed, de-duplicated, non-empty).
- `QueryPlan(concepts: tuple[Concept, ...], label: str = "")` with
  `to_dict`/`from_dict`; JSON shape: `{"label": ..., "concepts": [["a","b"], ...]}`.
- `load_query_plan(path)`, `parse_concept_flag("a|b|c")`.
- `boolean_query(plan) -> str`: `("a" OR "b") AND (...)`; quote/escape terms.
- `query_variants(plan, max_variants=64) -> list[tuple[str, ...]]`: deterministic
  cartesian product, one term per concept. Raise `ConfigurationError` (not a
  silent truncation) when over the cap; caller can pass `max_variants`.
- `flatten_terms(plan) -> list[str]`: unique folded terms for scoring.

### Capability + pipeline

- Add `Capabilities.boolean_query: bool = False` in `sources/base.py` (not a
  README capability-table column). Set true only for adapters verified against
  the real syntax (expect OpenAlex, arXiv, PubMed; Crossref/S2/openAIRE/acm
  stay false). Add a test pinning the set.
- `pipeline.search` accepts `query: str | QueryPlan`. Branch:
  - boolean-capable source: call once with `boolean_query(plan)`;
  - other sources: call once per variant (per-source `limit` split fairly)
    and merge with `models.dedupe`/`merge_sets`; aggregate `by_source` and
    errors, retries still go through `_retry` per call.
  - For every source, stamp relevance using `flatten_terms(plan)` via an
    explicit `terms=` argument on `relevance.score_papers`/`score_paper`.
- CLI `search`: positional `query` becomes `nargs="?"`; add `--concept`
  (appendable `a|b|c`) and `--query-file plan.json`; require exactly one of
  positional query / concepts / file (usage exit 2 otherwise). Update workspace
  search call.
- `SearchParams` gains optional `query_plan: dict | None` and log entry
  `outcome.variants` (list of `{terms, query, by_source}`); old logs without
  the key still load.
- MCP `search_papers`: accept optional `concepts: list[str]` and make `query`
  optional, validating the same XOR; keep the summary/page path unchanged.

## Tests

- `tests/test_query.py`: parse/validate, escaping, variant order + cap error,
  flatten terms, JSON round-trip.
- Pipeline with a fake `Source` recording calls: boolean source called once,
  fan-out source called per variant, union deduped, errors isolated.
- Scoring test: plan terms used, `"or"` never becomes a scored term.
- Workspace round-trip: plan persisted in `search`/`results.json`, legacy log
  without plan still reads.
- CLI/MCP: XOR validation and usage errors; README docs-guard update.

## Risks / decisions

- Boolean syntax differs between APIs; keep `boolean_query` opt-in per adapter
  after live checking, default fan-out is always correct but more requests.
- Fan-out multiplies requests: cap variants and share each source's `limit`.
- Wildcards (`vulnerab*`) work where supported (PubMed/arXiv/OpenAlex?);
  verify per adapter and document which sources honour them; never assume.
