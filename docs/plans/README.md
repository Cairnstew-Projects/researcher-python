# Feature plans — gaps against `docs/research-methods.md`

These plans cover the ten feature recommendations derived from the research-methods
reference. Each plan is scoped so it can be implemented and verified on its own.

All ten plans have landed and are covered by the offline suite; the table
remains the design record.

| # | Plan | Doc grounding | Size | Depends on | Status |
|---|------|---------------|------|------------|--------|
| 01 | [Concept-group query builder](01-concept-query-builder.md) | §1.2, §1.3, §10 | L | — | landed |
| 02 | [Venue / author scoping](02-venue-author-scoping.md) | §1.4, §10 | M | — | landed |
| 03 | [Vocabulary mining](03-vocabulary-mining.md) | §2, §10 | M | — | landed |
| 04 | [Round delta / saturation report](04-round-saturation-report.md) | §2, §10 | M | 03 (new-terms column) | landed |
| 05 | [Reference verification](05-reference-verification.md) | §9.2, §1.5 | M | — | landed |
| 06 | [Extraction template scaffold](06-extraction-template.md) | §3 | S | — | landed |
| 07 | [Themed synthesis matrix](07-themed-synthesis-matrix.md) | §2.2, §7.2 | M | — | landed |
| 08 | [Source composition report](08-source-composition-report.md) | §1.5, §7.3 | S | — | landed |
| 09 | [Age-adjusted citation sort/filter](09-age-adjusted-citations.md) | §10 | S | — | landed |
| 10 | [In-text citation lookup + outline scaffold](10-citation-lookup-and-outline.md) | §1.6, §9.1, §7.4, §8 | S–M | — | landed |

## Cross-cutting rules for every plan

- **Docs guard:** `tests/test_docs.py` checks that every CLI subcommand appears as
  `researcher_python <name>` in `README.md`, that `__all__` exports match
  `REQUIRED_EXPORTS`, and that the README capability table matches source
  capabilities. Any new subcommand/export/flag needs the matching README edit in
  the same change.
- **Offline tests:** tests never hit the network (AGENTS.md invariant 1). Use
  parser fixtures and fake `Source` subclasses or monkeypatched `pipeline`
  calls.
- **MCP budget:** the MCP tool list has a 20 KB test guard and the full profile
  has 20 tools. Prefer extending an existing tool (`report(kind=...)`,
  `search_papers` args, `synthesis` args) over adding a new tool; only add a new
  tool when the feature is a distinct workflow and update `TOOLS` / `LITE_TOOLS`
  tests deliberately.
- **Dependency policy:** standard library only unless a feature truly needs a
  dependency (`pyproject.toml` + `just lock`, never a Nix list).
- **Determinism:** pure transforms should be deterministic functions of their
  inputs. Anything that depends on the current year/clock takes an explicit
  argument and records it in the workspace log.
- **Validation:** `just test` (offline suite), `just check` (flake check) after a
  Nix-visible change.

## opencode-ci custom action plans

Separate plans for six repository-specific opencode-ci actions (prompts under
`prompts/`, wired via workflow template overrides or a local dispatch
workflow) live in [`opencode-ci-actions/`](opencode-ci-actions/README.md):

| # | Action | Wiring | Plan |
|---|--------|--------|------|
| 01 | `research-review` | `review-template` override | [opencode-ci-actions/01-research-review.md](opencode-ci-actions/01-research-review.md) |
| 02 | `test-repair` | `fix-ci-template` override | [opencode-ci-actions/02-test-repair.md](opencode-ci-actions/02-test-repair.md) |
| 03 | `adapter-audit` | new dispatch action | [opencode-ci-actions/03-adapter-audit.md](opencode-ci-actions/03-adapter-audit.md) |
| 04 | `mcp-audit` | new dispatch action | [opencode-ci-actions/04-mcp-audit.md](opencode-ci-actions/04-mcp-audit.md) |
| 05 | `docs-sync` | `docs-template` override | [opencode-ci-actions/05-docs-sync.md](opencode-ci-actions/05-docs-sync.md) |
| 06 | `recall-guard` | new dispatch action | [opencode-ci-actions/06-recall-guard.md](opencode-ci-actions/06-recall-guard.md) |

## Suggested landing order

1. **01 + 02** — retrieval quality (biggest gap; both touch `SearchFilters` and
   the pipeline, so land 01 first or together carefully to avoid conflicting
   edits in `pipeline.py`).
2. **03 + 04** — close the multi-round loop; 04 can show 03's new terms.
3. **05** — integrity guardrail for bibliographies.
4. **07 + 06** — analysis/reading half (themed synthesis + note scaffold).
5. **08, 09, 10** — reporting and write-up conveniences.
