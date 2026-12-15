# 04 — Round delta and saturation report

**Doc grounding:** §2 (*"stop when a round stops surfacing materially new
sources, terms or understanding"*), §10 round 4 (saturation declared from one
new seam plus corroborations).
**Status:** planned, not implemented. **Size:** M. **Depends on:** 03 for the
new-terms column (the report must work without it).

## Value

`workspace round` snapshots rounds, but nothing shows what each round added:
how many genuinely new records, overlap with previous rounds, per-query yield,
new vocabulary, or whether the search is approaching saturation.

## Scope

A read-only report derived from the workspace log (`search-log.jsonl`) and
round snapshots (`rounds/round-N/results.json` when present). No mutation, no
new search.

## Design

### New module `researcher_python/saturation.py` (pure)

- Inputs: log entries (iterable of dicts) and optional per-round paper id sets
  (loaded from snapshots; fallback to log fields when snapshots are missing).
- `round_summaries(entries, snapshots) -> list[RoundSummary]` with:
  `round`, `searches`, `identified` (sum of per-source counts), `unique` (total
  records after that round), `new` (records first seen in that round),
  `new_ratio` (`new / unique`), `overlap_previous` (ids shared with the prior
  round), `queries`, `channels`, `errors` (per-source error names), `by_round_new_ids`.
- Use logged `outcome.new`/`seen`/`total` per row where snapshots are absent;
  do not infer a number that is not in the log — expose `warnings` for missing
  snapshots or incomplete rounds (same honesty rule as PRISMA).
- `saturation_report(log_entries, snapshots=None, *, new_ratio_threshold=0.05,
  top_terms=10) -> SaturationReport` adds:
  - `rounds`: list above; `totals`; `latest`;
  - `new_terms`: optional vocabulary delta between rounds (call
    `vocabulary.mine_vocabulary` on the papers new in the latest round vs
    earlier, if 03 is present and papers are available; skip cleanly when not);
  - `verdict`: `continuing` / `approaching` / `saturated` from documented
    thresholds (`new_ratio <= threshold` and no new core labels in the latest
    round). State in output that this is a heuristic signal, not a proof.
- Renderers: JSON, Markdown table appendix (round, searches, identified,
  unique, new, new ratio, overlap, errors).

### Workspace integration

- `Workspace.round_report(threshold=...)` (read-only): load log + snapshots,
  return `SaturationReport`; no lock needed beyond read.
- CLI: `workspace saturation PATH [--threshold 0.05] [--format markdown|json]
  [--out FILE]` (new action under existing `workspace` parser; update help).
- MCP: extend `report(kind="saturation", workspace=...)`; the workspace is
  required, like PRISMA. `workspace_status` stays unchanged to keep replies
  small.
- README workspace section/table + mapping §11.

## Tests

- Build a temp workspace with fake searches across 3 rounds (or craft
  log/snapshot fixtures): assert per-round `new`, `unique`, `overlap`,
  `new_ratio`, `identified` sum and ordering.
- Threshold boundary tests: ratio == threshold, no new records, new core label
  added in latest round.
- Missing snapshot falls back to log fields with a warning; empty/one-round
  workspace works; malformed row does not crash (warning).
- Read-only assertion: workspace files unchanged after report.
- CLI JSON/Markdown output; MCP report extension; docs guard.

## Risks / decisions

- `outcome.new` is relative to the workspace at search time; for exact
  per-round id overlap snapshots are the source of truth. Keep both and label
  the provenance of each number.
- Saturation is a research judgement; never present the verdict as an
  instruction to stop — label it a signal with the thresholds shown.
