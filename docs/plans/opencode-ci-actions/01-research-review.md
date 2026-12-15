# 01 — `research-review` (repo-aware review prompt)

**Wiring:** override `review-template` in `.github/workflows/opencode-ci.yml`.
**Agent:** `plan` (read-only). **Status:** implemented (prompt + `review-template` override); manual dispatch and maintainer commit pending.
**Depends on:** none. **Size:** S.

## Fit

The generic `review` task is language-agnostic. This repository's review rules
are specific and enforced by convention plus tests: offline tests, one
dependency source, module-shaped sources, thin MCP delegates, docs drift
guards, and a measured recall baseline. A local prompt keeps review focused on
the failures this repo actually has.

## Prompt files

- `prompts/research-review.md` (new).

## Design

Frontmatter:

```yaml
---
name: research-review
description: Review a diff against researcher-python invariants and research integrity
agent: plan
---
```

`## Task` asks for a read-only review of the supplied diff/files (opencode-ci
provides diff/context; the prompt does not read the whole repo). The review
matrix:

1. **AGENTS.md invariants:** tests stay offline and deterministic; one
   dependency source (`pyproject.toml` + `uv.lock`, no dependency list in Nix);
   new source adapters are modules under `researcher_python/sources/` with one
   `_REGISTRY` entry; new MCP tools are thin `_tool_*` delegates and update
   `TOOLS`/`LITE_TOOLS` deliberately; docs/export/subcommand drift guards
   updated (`tests/test_docs.py`); no protected path edited to relax a check.
2. **Research integrity:** no deleted, skipped, weakened or baseline-moved
   tests/fixtures (`tests/fixtures/recall_benchmark.json`); citation/identifier
   normalisation preserved; parser changes stay fixture-testable; no
   `research-out/` treated as source.
3. **Correctness and scope:** behaviour matches the stated change; no unrelated
   refactors; no claim of verification without a command result.
4. **Error contracts:** user-facing failures stay `ResearcherError` subclasses;
   CLI maps `ConfigurationError` to exit 2; MCP returns error-as-data.

`## Constraints`: read-only, do not edit files; report only justified findings
with file and line; do not request network access or secrets; no vague style
nits.

`## Output`: Markdown findings ordered by severity (`high`/`medium`/`low`),
each with `file:line`, the violated invariant, rationale, and suggested fix;
end with `## Verification gaps` listing tests/commands the diff should add or
run, or `none`.

## Wiring

In `.github/workflows/opencode-ci.yml`, under `with:`:

```yaml
review-template: "research-review"
```

Leave `pr-template` alone (default `pr-review-fix` is the PR automation);
`review-template` serves the manual `review` dispatch task. A read-only PR
review can be added later as its own local workflow if wanted.

## Checklist

### Implement

- [x] Read `AGENTS.md`, `README.md`, `tests/test_docs.py` and existing
      `prompts/feature.md` to align tone and variables.
- [x] Write `prompts/research-review.md` with the frontmatter above and
      `## Task` / `## Constraints` / `## Output`.
- [x] Keep the prompt free of required variables; optional scope uses
      `{{default "the current diff" .scope}}` if referenced.
- [x] Add `review-template: "research-review"` to
      `.github/workflows/opencode-ci.yml`.

### Verify

- [x] `opencode-ci prompt lint --strict prompts/research-review.md` passes.
- [x] `opencode-ci prompt render --template research-review --no-preamble`
      shows the full prompt without `<no value>`.
- [x] `actionlint` passes on `.github/workflows/opencode-ci.yml`.
- [x] Offline suite still passes: `nix develop --command python -m pytest tests/ -q`
      (no code changed, so this is a sanity check).
- [ ] Manual dispatch `task=review` on a real diff; inspect the artifact and
      confirm findings cite files/lines and do not propose edits.
- [ ] Human/maintainer commit of `prompts/` and `.github/` (protected paths).

### Done

- [ ] Update this plan's status to implemented and record the commit SHA.

## Risks / decisions

- Keep it read-only so review never competes with `implement`/`fix-ci` edits.
- Do not duplicate the built-in review prompt's generic style advice; only
  repo-specific invariants and integrity checks.
- If the built-in prompt is later updated with a better output schema, adopt
  the schema rather than fork it.
