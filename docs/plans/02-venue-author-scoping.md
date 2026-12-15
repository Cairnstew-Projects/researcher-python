# 02 — Venue and author scoping

**Doc grounding:** §1.4 (indexing databases identify journals and key authors),
§10 round 3 (*"discipline-scoped venue namespace returned the right
literature"*).
**Status:** planned, not implemented. **Size:** M. **Depends on:** none.

## Value

Filters currently cover year, field and work type only. The documented
worked log found the gap was **venue namespace**, not keywords; author scoping
also tracks key authors across rounds. Add `venue` and `author` to the one
filter object every source already accepts.

## Scope

Extend `SearchFilters` with `venue: str = ""` and `author: str = ""`, pushed
down where an API supports it and applied locally otherwise. Unknown
venue/author on a record is kept (same "unknown is not evidence" rule as
`year`, D23), so a filter never silently hides grey literature.

## Design

### `sources/base.py`

- Add `venue: str = ""`, `author: str = ""` to `SearchFilters` (trimmed in
  `__post_init__`); include in `active`.
- `matches_filters(paper, filters, query)`: folded substring match —
  `fold(filters.venue)` in `fold(paper.venue)`; `author` matches any
  `Author.name` (and organisation names) folded; empty record field ⇒ keep.
- Add helpers `fold_match`/`author_match` if reusable from `enrich`/`matrix`.

### Adapter pushdown (with local `apply_filters` guard)

| Source | venue | author |
|---|---|---|
| `openalex` | `filter=primary_location.source.display_name.search:<q>` (verify key live) | `filter=raw_author_name.search:<q>` (verify) |
| `crossref` | habanero `query_container_title` (query.container-title) | `query_author` (query.author) |
| `acm` | inherits Crossref prefix view; keep prefix filter intact | inherits |
| `pubmed` | append ` AND "<q>"[ta]` (escape quotes) | append ` AND "<q>"[au]` |
| `arxiv` | no pushdown; local | `au:"<q>"` |
| `semantic_scholar`, `openaire` | no pushdown; local | no pushdown; local |

Every pushdown is still guarded locally because arXiv/Crossref/S2 query fields
can match broader text; add fixture assertions that the request params carry
the pushed key and local filtering drops a non-matching hit.

### Pipeline / workspace / CLI / MCP

- `pipeline.search` convenience kwargs `venue=`, `author=`; passing them with
  an explicit `filters=` raises, consistent with `field`/`year_from`.
- `Workspace.search` forwards both; `SearchParams` gains `venue`/`author` and
  old logs default to `""`; `_build_entry` writes them.
- CLI `search --venue TEXT --author TEXT`; library `rp.search(..., venue=...)`.
- MCP `search_papers` arguments `venue`, `author`.
- README "Narrowing a search" section + flag list updated.

## Tests

- `tests/test_filters.py` (or existing filters suite): validation/stripping,
  case/punctuation folding, multi-author match, empty record field kept,
  `active` true.
- Per-adapter fixtures: OpenAlex/Crossref/PubMed/arXiv request kwargs include
  the pushed filter; local `apply_filters` rejects wrong venue/author; acm
  retains `prefix:10.1145`.
- Pipeline/workspace: convenience kwarg forwarding, conflict error with
  `filters=`, log round-trip and legacy default.
- CLI/MCP args; README docs guard.

## Risks / decisions

- OpenAlex exact filter keys must be verified live (`search` vs `filter`
  display-name filters differ); if a key is unreliable, drop that pushdown and
  keep the local match — correctness first.
- Confirm the "unknown kept" policy in README; it is consistent with D23 but
  meant for judgement-heavy data. If a caller wants strict scoping, a second
  flag can come later.
