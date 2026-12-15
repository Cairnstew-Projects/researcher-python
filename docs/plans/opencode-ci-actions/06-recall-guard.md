# 06 — `recall-guard` (recall benchmark regression check)

**Wiring:** new `workflow_dispatch`-only local action (shared dispatch
workflow; see plan 03). **Agent:** `plan` (read-only).
**Status:** implemented (prompt + shared local dispatch workflow); manual dispatch and maintainer commit pending. **Depends on:** 03's shared workflow
design. **Size:** M.

## Fit

The repo has a pinned recall baseline and a documented rule that scoring/floor
defaults only change with measurement (PROGRESS D38, README recall section).
A read-only action replays the committed recall fixture (and optionally a
workspace pool/gold set supplied in scope) and reports coverage, recall@5/10/20,
MRR, purity and rank shape against the baseline, so a scoring change cannot
silently degrade retrieval.

## Prompt files

- `prompts/recall-guard.md` (new).
- Workflow entry in `.github/workflows/opencode-local.yml` with action
  `recall-guard`.

## Design

Frontmatter:

```yaml
---
name: recall-guard
description: Replay the recall benchmark and report any baseline regression
agent: plan
---
```

`## Task`: run the committed benchmark and report metrics:

- Committed fixture: `python scripts/benchmark_search.py --fixture
  tests/fixtures/recall_benchmark.json` (local equivalent:
  `just recall-fixture`; in CI use the uv venv, no `just` assumption).
- Optional workspace pool/gold/log when `scope` names them (never default to
  `research-out/`; treat it as local output, not source, and do not modify it).
- Report: coverage, recall@5/10/20, MRR, purity and rank shape per config;
  compare with `tests/fixtures/recall_benchmark.json` baseline and the
  documented CW1 numbers in README/PROGRESS D38.
- Also run/check `tests/test_recall_benchmark.py` (fixture regression guard).
- Flag any drop, and if asked for a proposal only, suggest an opt-in
  `relevance.score_paper` override (`field_weights`, `phrase_bonus`,
  `coverage_weight`) with numbers — never change production defaults without
  explicit approval and updated README/D38 evidence.

`## Constraints`: read-only by default; no network; never modify
`tests/fixtures/recall_benchmark.json`, `relevance.py` defaults, or
`research-out/` as source; never silently weaken a baseline; report numbers
before conclusions; do not add dependencies.

`## Output`: a metrics table (config | coverage | R@5 | R@10 | R@20 | MRR |
purity | rank shape), a `## Baseline` comparison with explicit deltas, a
`## Verdict` (`pass` / `regression` / `external-failure`), and an optional
`## Proposal` with measured trade-offs (or `none`).

## Wiring

Uses `.github/workflows/opencode-local.yml` from plan 03: `action=recall-guard`,
`agent: plan`, gate-first, `workflow_dispatch` only. Schedule is deferred until
manual runs are reviewed.

## Checklist

### Implement

- [x] Read `scripts/benchmark_search.py`, `tests/test_recall_benchmark.py`,
      `tests/fixtures/recall_benchmark.json`, README recall section and
      PROGRESS D38 evidence.
- [x] Write `prompts/recall-guard.md` with the frontmatter above; use
      `{{default "" .scope}}` and tell the prompt to ignore blank scope.
- [x] Register `recall-guard` in the shared local workflow action choices.
- [x] Ensure the workflow setup has the uv environment (same as existing
      workflow) so `python scripts/benchmark_search.py ...` works without
      `just`.

### Verify

- [x] `opencode-ci prompt lint --strict prompts/recall-guard.md` passes.
- [x] `opencode-ci prompt render --template recall-guard --no-preamble`
      renders cleanly.
- [x] `actionlint` passes on the shared workflow.
- [x] Locally run `just recall-fixture` (and the test) to confirm baseline
      numbers before wiring the action.
- [ ] Manual dispatch `action=recall-guard` with `confirm-spend=true`; check
      the artifact reports a `pass` verdict and no file edits.
- [ ] Human/maintainer commit of `prompts/` and `.github/` (protected paths).

### Done

- [ ] Update plan status, index wiring table, and record the commit SHA.

## Risks / decisions

- Fixture baseline values live in `tests/fixtures/recall_benchmark.json` and
  `tests/test_recall_benchmark.py`; if baseline changes legitimately, update
  both plus README/D38 in the same measured change.
- A recall regression can be an intentional trade-off; the action reports and
  proposes, never edits defaults.
- Avoid reading `research-out/` automatically because it is local output; only
  use a path explicitly provided in `scope`.
