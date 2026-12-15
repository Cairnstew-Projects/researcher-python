# 02 — `test-repair` (repo-specific CI repair prompt)

**Wiring:** override `fix-ci-template` in `.github/workflows/opencode-ci.yml`.
**Agent:** `build`. **Status:** implemented (prompt + `fix-ci-template` override); manual dispatch and maintainer commit pending.
**Depends on:** none. **Size:** S.

## Fit

Failures in this repo follow a known menu: offline test failure, docs drift
guard (`tests/test_docs.py`), MCP tool-catalogue budget (`tools/list` size),
`uv.lock` freshness, Nix sandbox / untracked-module trap, or flaky stdio test.
The generic `fix-ci` prompt does not know these guards or that `research-out/`
and live probes are not test inputs.

## Prompt files

- `prompts/test-repair.md` (new).

## Design

Frontmatter:

```yaml
---
name: test-repair
description: Reproduce and minimally repair researcher-python CI/test failures
agent: build
---
```

`## Task`: given the failing check/run context, reproduce the failure first,
classify it, then make the smallest repair that addresses the root cause.

Repository failure menu to check explicitly:

- **Offline suite:** `uv run python -m pytest tests/ -q` in CI (or
  `nix develop --command python -m pytest tests/ -q` / `just test` locally).
- **Docs drift:** `tests/test_docs.py` — new CLI subcommand/flag, env key,
  public export (`REQUIRED_EXPORTS`) or capability-table row needs `README.md`
  or `.env.example` updated in the same change.
- **MCP budget/contract:** `tests/test_mcp_server.py` and
  `tests/test_mcp_coursework.py` — `tools/list` must stay under 20,000 bytes;
  `TOOLS`/`LITE_TOOLS` must match registrations; prefer extending an existing
  tool over adding one.
- **Lockfile:** `uv.lock` must be rewritten with `just lock` after a
  `pyproject.toml` change, never hand-edited.
- **Nix/untracked module:** `nix flake check --no-build` does not catch an
  untracked `researcher_python/` module; stage it and run `just preflight`.
- **External failures:** Semantic Scholar HTTP 429, missing optional extras
  (`pypdf`, `mcp`), or manual `scripts/verify_live.py` probes are external —
  report them instead of masking them in offline tests.

`## Constraints`: never delete/skip/xfail/weaken tests or loosen a linter;
never add a runtime dependency to a Nix file (only `pyproject.toml` + `just
lock`); do not edit protected automation to pass; do not read/write secrets or
`research-out/` as source; keep the diff bounded to the failing check and its
root cause; stop and report if the fix needs a product decision or a network
dependency.

`## Output`: 1. reproduced command + exact failure; 2. root-cause
classification from the menu (or `external`); 3. files changed and why; 4.
verification commands and results; 5. residual risk / follow-up, or
`none`.

## Wiring

In `.github/workflows/opencode-ci.yml`, under `with:`:

```yaml
fix-ci-template: "test-repair"
```

The defaults workflow runs `fix-ci` with agent `build`; the prompt frontmatter
also declares `agent: build` for direct renders/runs.

## Checklist

### Implement

- [x] Read `AGENTS.md`, `justfile`, `.github/workflows/ci.yml`,
      `tests/test_docs.py`, `tests/test_mcp_server.py` for exact commands and
      guards.
- [x] Write `prompts/test-repair.md` with the frontmatter above and the
      failure menu, constraints and output contract.
- [x] Add `fix-ci-template: "test-repair"` to
      `.github/workflows/opencode-ci.yml`.

### Verify

- [x] `opencode-ci prompt lint --strict prompts/test-repair.md` passes.
- [x] `opencode-ci prompt render --template test-repair --no-preamble` has no
      unresolved placeholders.
- [x] `actionlint` passes on the workflow.
- [ ] Manual dispatch `task=fix-ci` against a known failing run (or a
      throwaway broken test on a branch) produces a minimal, verified repair.
- [x] Prompt never instructs skipping tests or adding dependencies to Nix.
- [ ] Human/maintainer commit of `prompts/` and `.github/` (protected paths).

### Done

- [ ] Update plan status and record the commit SHA.

## Risks / decisions

- `fix-ci` consumes tokens and can loop; the prompt must require a bounded
  single repair and stop on product decisions.
- Keep commands environment-aware (`uv run` in CI, `nix develop` locally)
  instead of assuming one tool path.
- Do not let the prompt "fix" flaky tests by increasing sleeps/retries; prefer
  deterministic wait/handshake fixes or report as external.
