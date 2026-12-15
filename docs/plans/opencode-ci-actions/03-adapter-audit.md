# 03 — `adapter-audit` (source-adapter contract audit)

**Wiring:** new `workflow_dispatch`-only local action (shared dispatch
workflow; see below). **Agent:** `plan` (read-only).
**Status:** implemented (prompt + shared local dispatch workflow); manual dispatch and maintainer commit pending. **Depends on:** none. **Size:** M.

## Fit

Every source adapter must be honest about capabilities, filter pushdown,
offline parsing and failure isolation. Adapter drift is quiet: a capability
flag changes, a filter gains a server-side clause without the local guard, or a
new parser loses fixture coverage. A read-only audit catches gaps before live
probes do.

## Prompt files

- `prompts/adapter-audit.md` (new).
- Workflow entry added to `.github/workflows/opencode-local.yml` (new shared
  dispatch workflow for the new actions) with action `adapter-audit`.

## Design

Frontmatter:

```yaml
---
name: adapter-audit
description: Audit researcher-python source adapters against the adapter contract
agent: plan
---
```

`## Task`: audit one adapter (from scope, or all adapters when scope is blank)
against the repository's adapter contract:

1. **Registry and shape:** module at
   `researcher_python/sources/<name>_source.py`; one `_REGISTRY` entry in
   `researcher_python/sources/__init__.py`; lazy optional-dependency imports;
   no network at construction.
2. **Capability honesty:** `Capabilities` flags
   (`search/get/references/citations/pdf/enrich/boolean_query`) match what the
   adapter implements; unsupported operations call `require_support` and raise
   `UnsupportedOperation`; `researcher_python sources --format json` and the
   README capability table agree with the flags (`tests/test_docs.py`).
3. **Filter consistency:** server-side pushdown for `field`, year window,
   work types, `venue`, `author` agrees with the local `apply_filters` /
   `matches_filters` guard, and an omitted pushdown is still enforced locally.
4. **Parser and fixtures:** parsing is a pure, fixture-testable function;
   identifier normalisation goes through `ids.py`; no live HTTP in tests.
5. **Failure isolation:** source errors surface as `SourceError` / retryable
   classification per `errors.py` and `_retry`, not as raw exceptions; pipeline
   partial failure returns other sources' results.
6. **Live-verification status:** README / `scripts/verify_live.py` status
   matches what is actually verified; no claim beyond fixtures without a manual
   probe.

`## Constraints`: read-only; never call the network or live APIs; report only
gaps with `file:line` and the exact test that would catch each one; do not
propose new dependencies or new external services; do not edit code.

`## Output`: a Markdown table `Adapters | Contract check | Status
(ok/gap/unknown) | Evidence (file:line) | Missing test`, followed by a short
list of priority fixes and `## Out of scope` for live verification that must
be run manually.

## Wiring (shared local workflow)

Create `.github/workflows/opencode-local.yml`, `workflow_dispatch` only, with
inputs:

- `action` choice: `adapter-audit`, `mcp-audit`, `recall-guard` (default
  `adapter-audit`);
- `scope` string (adapter name or audit focus; blank = all);
- `confirm-spend` boolean (must be true to run the paid step).

The workflow checks out, sets up the environment used by the existing workflow
(`setup-uv` + `uv sync --locked --all-extras --group dev`), runs
`command: gate`, branches on `should_run`, then calls
`Cairnstew-Projects/opencode-ci@<pinned SHA>` with `command: run`,
`prompt-template: ${{ inputs.action }}`, `agent: plan`, `prompt-dir: prompts`,
and `vars: scope=<scope>`. It mirrors the existing workflow's credential
mechanism (OIDC client id/environment, no secret inputs) and never runs on
push or schedule. Prompt frontmatter also sets `agent: plan` as a second
guard.

## Checklist

### Implement

- [x] Read `researcher_python/sources/base.py`, `sources/__init__.py`,
      `tests/test_filters.py`, `tests/test_base.py` and
      `scripts/verify_live.py` for the exact contract.
- [x] Write `prompts/adapter-audit.md` with the frontmatter above and
      `{{default "all adapters" .scope}}` in `## Task`.
- [x] Add `opencode-local.yml` with `action=adapter-audit`, gate-first flow,
      `workflow_dispatch` only, and pinned opencode-ci action SHA matching the
      existing workflow.
- [x] Add `adapter-audit` to the local workflow's permissions/credentials
      mirroring `opencode-ci.yml`.

### Verify

- [x] `opencode-ci prompt lint --strict prompts/adapter-audit.md` passes.
- [x] `opencode-ci prompt render --template adapter-audit --var scope=arxiv
      --no-preamble` renders cleanly.
- [x] `actionlint` passes on `.github/workflows/opencode-local.yml`.
- [ ] Manual `workflow_dispatch` with `confirm-spend=true` on one adapter; the
      artifact is a gap table with `file:line` evidence and no edits.
- [x] Prompt contains no command that performs a live network request.
- [ ] Human/maintainer commit of `prompts/` and `.github/` (protected paths).

### Done

- [ ] Update plan status, index wiring table, and record the commit SHA.

## Risks / decisions

- Shared dispatch workflow avoids duplicating gate/credential YAML across
  three new plan actions; if opencode-ci later supports custom tasks in
  `opencode-defaults.yml`, fold these back into it.
- Audit output must distinguish "gap" from "unknown" so missing fixture
  knowledge is not reported as a defect.
- Weekly scheduling is deferred until manual runs have been reviewed; add a
  schedule only if artifacts stay signal-heavy.
