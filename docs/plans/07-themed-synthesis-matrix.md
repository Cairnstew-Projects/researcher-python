# 07 — Theme × source synthesis matrix

**Doc grounding:** §2.2 and §7.2 — themes down the side, sources across the
top, cells hold brief notes/quotes/page numbers, plus a synthesis column for
the author's critical voice (empty cells are fine).
**Status:** planned, not implemented. **Size:** M. **Depends on:** none.

## Value

The current `synthesis` is a cross-tab of a dimension against triage-label
counts — useful as a summary, but not the methodology's synthesis matrix.
Add the themed layout: themes × included sources with matched cells and a
synthesis column, while preserving the existing cross-tab.

## Scope

- Explicit themes (name + terms) or derived themes from the included papers'
  `keywords`.
- One row per theme, one column per included source (compact cite key/id),
  cells containing a short matched snippet/note/keyword, final `synthesis`
  column blank for author notes.
- Read-only; default set is included (`core` + `general`) like `handoff`,
  with an override flag.

## Design

### Themes and matching (`matrix.py` or new `themes.py`)

- `Theme(name: str, terms: tuple[str, ...])`; `parse_theme_flag("Name=t1,t2")`;
  load `--themes-file themes.json` shape `[{"name": ..., "terms": [...]}]`.
- Derive when not supplied: collect folded `Paper.keywords` across included
  papers, keep terms in ≥ `--min-theme-papers` (default 2), top N
  (`--top-themes`, default 12), sorted by count then term; each is a theme
  with its keyword as term. Warn when no keywords exist (empty matrix rather
  than crashing).
- `match_theme(paper, theme) -> str`: folded substring search in title,
  abstract, keywords, notes; return a short deterministic snippet around the
  first match (collapse whitespace, truncate ~160 chars) or `""`; if the match
  is in notes, preserve its text. Empty cell allowed per §2.2.
- `themed_synthesis(papers, themes, *, cite_keys=None, labels=("core","general"))
  -> ThemedSynthesis` returning columns ordered deterministically (cite key /
  id, then title), rows in theme input order; reuse `matrix.bibtex_pairs` so
  column headers match handoff/matrix `cite_key`.
- Renderers `render_themed_csv`, `render_themed_markdown` (JSON optional),
  escaping via existing CSV/Markdown cell helpers; final column `synthesis`
  left empty.

### CLI / MCP

- `synthesis --style cross-tab|themes` (default `cross-tab`, preserving
  current outputs and `--dimension` behaviour). `--theme`, `--themes-file`,
  `--min-theme-papers`, `--top-themes`, `--labels` / `--all`.
- MCP: extend `_tool_synthesis`/`report(kind="synthesis")` with `style` and
  `themes`; update instructions only if needed; no new tool.
- README synthesis examples (show the themed matrix) + mapping §11.

## Tests

- Pure: theme parsing/validation; derived themes sorted deterministically;
  multi-theme membership counts in both rows; snippet truncation/newline
  collapse; empty cells; cite keys match `matrix`/`handoff` for the same set;
  no keywords → empty, warning.
- Renderers: CSV quoting of commas/quotes/newlines, Markdown escaping, stable
  output on reordered input (sort papers canonically by key).
- CLI: `--style themes` with fixture file, old cross-tab tests unchanged;
  MCP parity; docs guard.

## Risks / decisions

- Matching is lexical (aligned with `relevance.py`); document that this is a
  scaffold for the author's synthesis, not automatic theme detection.
- Large theme/source counts produce a wide table; default labels and top-N
  caps keep output manageable; `--all` / explicit `--theme` opt in to more.
