# 04 — `mcp-audit` (MCP contract and context-budget audit)

**Wiring:** new `workflow_dispatch`-only local action (shared dispatch
workflow; see plan 03). **Agent:** `plan` (read-only).
**Status:** implemented (prompt + shared local dispatch workflow); manual dispatch and maintainer commit pending. **Depends on:** 03's shared workflow
design. **Size:** M.

## Fit

The MCP face is a third public surface with quiet structural contracts: the
`tools/list` catalogue has a 20,000-byte guard, tools are thin delegates over
shared logic, errors are returned as data, and paging has read-only/provenance
invariants. Recent work folded tools and added `report(kind=...)` parameters;
an audit prevents schema growth and contract drift.

## Prompt files

- `prompts/mcp-audit.md` (new).
- Workflow entry in `.github/workflows/opencode-local.yml` with action
  `mcp-audit`.

## Design

Frontmatter:

```yaml
---
name: mcp-audit
description: Audit researcher-python MCP tool contracts and context budget
agent: plan
---
```

`## Task`: audit `researcher_python/mcp_server.py` and its tests for:

1. **Registration parity:** every `TOOLS` entry has one matching registration
   in `build_server`; `LITE_TOOLS` matches `_LITE_EXCLUDED`; no unlisted or
   duplicate tool; full profile stays at the documented tool count.
2. **Context budget:** measure the `tools/list` JSON size against the 20,000
   byte guard in `tests/test_mcp_server.py`; flag growth from schema/docstring
   expansion and prefer extending an existing tool (`report(kind=...)`,
   `search_papers` args) over adding a tool.
3. **Thin delegates:** `_tool_*` calls the shared library/CLI function; it does
   not reimplement pipeline, matrix, handoff or vocabulary logic.
4. **Validation parity:** MCP parameter rules match CLI (`report` kind/format
   exclusivity, `search_papers` concepts-vs-query exclusivity, paging
   defaults, `detail` vs `fields` precedence, URL/prefix resolution).
5. **Error contract:** user errors return `_ok`/`_fail` payloads with
   `ok: false`, error class and message; no exception crosses the tool
   boundary.
6. **Paging/provenance:** cache signatures include every result-changing
   input; a page after the first returns `cached_search` or read-only
   `workspace_set`; it never appends a log row or mints a second `search_id`.
7. **Lazy import:** `import researcher_python` does not import `mcp`; a
   missing optional extra raises a clear message naming the extra.
8. **Tests:** run `tests/test_mcp_server.py`, `tests/test_mcp_coursework.py`
   and `tests/test_docs.py`; report missing assertions as suggested tests.

`## Constraints`: read-only; no network; no live MCP client session against
external services; cite exact `file:line` and a concrete test/fix for every
finding; do not propose a new tool when an existing tool can absorb the
behaviour.

`## Output`: a Markdown table `Area | Status (ok/gap/unknown) | Evidence
(file:line) | Suggested fix/test`, then `## Suggested tests` with names/purposes
and `## Budget` with measured bytes vs the 20,000 limit.

## Wiring

Uses `.github/workflows/opencode-local.yml` from plan 03: `action=mcp-audit`,
`agent: plan`, gate-first, `workflow_dispatch` only.

## Checklist

### Implement

- [x] Read `researcher_python/mcp_server.py` (`TOOLS`, `LITE_TOOLS`,
      `_register`/`build_server`, `_tool_report`, `_tool_search`),
      `tests/test_mcp_server.py`, `tests/test_mcp_coursework.py`.
- [x] Write `prompts/mcp-audit.md` with the frontmatter above and `## Task` /
      `## Constraints` / `## Output`.
- [x] Register `mcp-audit` in the shared local workflow action choices.

### Verify

- [x] `opencode-ci prompt lint --strict prompts/mcp-audit.md` passes.
- [x] `opencode-ci prompt render --template mcp-audit --no-preamble` renders
      cleanly.
- [x] `actionlint` passes after the shared workflow change.
- [ ] Manual dispatch of `action=mcp-audit` with `confirm-spend=true`; inspect
      the artifact for concrete evidence and a measured budget number.
- [x] Offline MCP tests still pass (no code changed, sanity check).
- [ ] Human/maintainer commit of `prompts/` and `.github/` (protected paths).

### Done

- [ ] Update plan status, index wiring table, and record the commit SHA.

## Risks / decisions

- The 20,000-byte budget measurement must use the real registered schema (as
  the existing test does), not a hand count; if the guard changes, update the
  prompt and `tests/test_mcp_coursework.py` together.
- Audit stays read-only; fixes for findings are separate `implement` or manual
  changes.
