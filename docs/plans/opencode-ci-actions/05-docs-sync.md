# 05 — `docs-sync` (repo-specific docs prompt)

**Wiring:** override `docs-template` in `.github/workflows/opencode-ci.yml`.
**Agent:** `build`. **Status:** implemented (prompt + `docs-template` override); manual dispatch and maintainer commit pending.
**Depends on:** none. **Size:** S.

## Fit

The generic `docs` task does not know this repo's drift guards or the short
`PROGRESS.md` protocol. Docs here are executable contracts: `tests/test_docs.py`
checks every CLI subcommand in `README.md`, `__all__` exports against
`REQUIRED_EXPORTS`, env keys against `.env.example`, and the README capability
table against adapter capabilities.

## Prompt files

- `prompts/docs-sync.md` (new).

## Design

Frontmatter:

```yaml
---
name: docs-sync
description: Sync researcher-python README, docs and PROGRESS with the code
agent: build
---
```

`## Task`: bring docs in line with the current code and recent diffs:

1. **README drift:** every CLI subcommand appears as
   `researcher_python <name>`; flags, env keys, public API exports, MCP tool
   table/`report(kind=...)` rows and source capability table match code and
   tests.
2. **Method mapping:** update `docs/research-methods.md` mapping/coverage notes
   only when a feature's method grounding changes; do not rewrite the reference.
3. **PROGRESS protocol:** edit the `## Resume here` block in place and append
   the dated work-log line for the current change; keep it short (no essays).
4. **Plan status:** when a plan in `docs/plans/` has landed, update its status
   line and the index if needed.
5. **Verification:** run `tests/test_docs.py` (and the relevant focused tests
   if a code example changed); report commands and results.

`## Constraints`: do not weaken or delete drift tests; do not touch protected
automation except the explicit allow-list in `AGENTS.md` (and never to relax
checks); no live network; do not invent flags/behaviour — read the code and
tests; keep `PROGRESS.md` concise and edit in place.

`## Output`: files changed with a one-line reason, verification commands and
results, and any drift found that requires a code/product decision rather than
a doc edit.

## Wiring

In `.github/workflows/opencode-ci.yml`, under `with:`:

```yaml
docs-template: "docs-sync"
```

The weekly docs cadence and manual `task=docs` dispatch then use the local
prompt. Keep `docs-cadence`/`docs-day` unchanged.

## Checklist

### Implement

- [x] Read `tests/test_docs.py`, `README.md` drift sections, `PROGRESS.md`
      resume block, and `AGENTS.md` protected-path rule.
- [x] Write `prompts/docs-sync.md` with the frontmatter above and `## Task` /
      `## Constraints` / `## Output`.
- [x] Add `docs-template: "docs-sync"` to `.github/workflows/opencode-ci.yml`.

### Verify

- [x] `opencode-ci prompt lint --strict prompts/docs-sync.md` passes.
- [x] `opencode-ci prompt render --template docs-sync --no-preamble` renders
      cleanly.
- [x] `actionlint` passes on the workflow.
- [ ] Manual dispatch `task=docs` in `plan` mode first; confirm proposed edits
      are doc-only and do not weaken guards.
- [x] Offline suite passes after the change (sanity check).
- [ ] Human/maintainer commit of `prompts/` and `.github/` (protected paths).

### Done

- [ ] Update plan status and record the commit SHA.

## Risks / decisions

- Docs automation can accidentally churn prose; bound it to drift surfaces and
  the `PROGRESS.md` protocol.
- Keep `PROGRESS.md` edits append-only in the log and replace-in-place only in
  the `Resume here` block.
- Never let the prompt "fix" a failing docs guard by editing the guard.
