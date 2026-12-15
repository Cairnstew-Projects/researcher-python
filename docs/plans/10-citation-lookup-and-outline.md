# 10 — In-text citation lookup + outline scaffold

**Doc grounding:** §1.6/§9.1 (Harvard / Cite Them Right citations, reference
list as you go), §7.4 (literature-review report structure), §8 (research
proposal structure, Gantt chart, risk register).
**Status:** planned, not implemented. **Size:** S–M. **Depends on:** none.

## Value

Two write-up conveniences: (a) the package formats reference lists but offers
no way to emit in-text citations keyed by the same ids/cite keys, and (b)
`handoff` ships evidence but not the report skeleton the method expects. Both
are small, documentation-shaped outputs that keep prose human-owned.

## Part A — In-text citation lookup

### Design

- `format.py`: review `harvard_citation`/`harvard_citation_map`; add
  deterministic disambiguation for same author+year collisions
  (`(Smith, 2020a)`, `(Smith, 2020b)` ordered by title/year) in a new
  `harvard_citation_entries(papers) -> list[dict]` or extend the map. Keep
  `harvard_citation(paper)` signature compatibility for existing callers.
- CLI `cite`: accepts identifiers, `--from-file FILE`, `--workspace DIR`,
  `--style harvard` (only style, explicit error otherwise), `--format
  table|json|markdown|text`, `--out FILE`. Reuse the same argument/input
  helpers as `bibliography` rather than re-implementing file loading. Output
  keys use `primary_id` or the cite key from `format.bibtex_pairs`, matching
  `matrix` `cite_key` and `handoff` `citation-map.json`.
- Library export `harvard_citation_map` (already present; ensure
  `harvard_citation_entries` exported and added to `REQUIRED_EXPORTS` if new).
- MCP: add `cite(identifiers/from_file/workspace)` or extend `bibliography`
  with `in_text=True`; prefer extending `bibliography` to avoid tool growth
  if the return shape can stay coherent.
- Tests: author-count cases (1/2/3/4+), organisation author, missing year
  `n.d.`, no-author title case, same-year disambiguation determinism, key
  parity with matrix/handoff, CLI/MCP parity, README docs guard.

## Part B — Outline scaffold in `handoff`

### Design

- New pure module `researcher_python/outline.py`:
  - `render_outline(kind="literature-review"|"proposal", *, topic="",
    include_tables=True) -> str`.
  - Literature-review skeleton from §7.4: Introduction (background,
    motivation, scope), Research problem (problem statement, research issues,
    aim/objectives), States of the arts (taxonomy, theme sections, critical
    discussion), Conclusion (established theory, strengths/limitations, open
    issues, future work). Empty prompts only, no generated prose.
  - Proposal skeleton from §8: Introduction, Description of the project
    (problem, aim/objectives split secondary/primary, deliverables/milestones,
    roadmap), Literature review, Project methods (project type, methodology,
    artefact methods by project type, evaluation), Project scheduling
    (activity/outcome/resources table usable as Gantt schedule), Project risk
    management (risk register table: risk, likelihood, impact, mitigation,
    contingency), References. Markdown tables left blank.
  - Deterministic, no invented citations.
- `handoff.py`: add opt-in `--outline [literature-review|proposal|both]`
  (`include_outline: str | None = None` in library/MCP); writes `outline.md`
  (or `outline-literature-review.md` / `outline-proposal.md` for both) and
  lists it in `handoff.json` file index + README note. Without the flag the
  bundle is unchanged (backwards compatible).
- Tests: every required section/heading from §7.4/§8 present; tables parse as
  Markdown; no placeholder citations/prose; determinism; handoff with/without
  outline file list; CLI/MCP option; docs guard.

## Shared risks / decisions

- Outlines/templates contain structure and prompts only; the author writes
  the content (consistent with §9.2 GenAI rules).
- If collision disambiguation changes existing `harvard_citation_map` output,
  add it as a separate function or update existing tests deliberately rather
  than silently changing citations.
- Keep Part A and Part B as two commits if implemented together; they are
  independent.
