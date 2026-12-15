# opencode-ci custom action plans

Plans for six repository-specific opencode-ci actions recommended for this
repo. Each action is a Markdown prompt in `prompts/<name>.md` (frontmatter
`name`, `description`, `agent`; sections `## Task`, `## Constraints`,
`## Output`). Existing actions are wired by overriding a `*-template` input in
`.github/workflows/opencode-ci.yml`; genuinely new actions need a local
workflow that calls the composite action directly.

> **Protected paths:** opencode-ci restores `.github/`, `.opencode-ci.json`,
> `prompts/` and `opencode.json` before it commits. Prompt and workflow files
> must therefore land in a human/maintainer commit before the actions can run.

## Plans

| # | Action | Wiring | Agent | Plan |
|---|--------|--------|-------|------|
| 01 | `research-review` | override `review-template` | `plan` | [01-research-review.md](01-research-review.md) |
| 02 | `test-repair` | override `fix-ci-template` | `build` | [02-test-repair.md](02-test-repair.md) |
| 03 | `adapter-audit` | new dispatch action | `plan` | [03-adapter-audit.md](03-adapter-audit.md) |
| 04 | `mcp-audit` | new dispatch action | `plan` | [04-mcp-audit.md](04-mcp-audit.md) |
| 05 | `docs-sync` | override `docs-template` | `build` | [05-docs-sync.md](05-docs-sync.md) |
| 06 | `recall-guard` | new dispatch action | `plan` | [06-recall-guard.md](06-recall-guard.md) |

## Shared implementation rules

- **Prompt contract:** each prompt has specific `description`, a single
  `## Task`, explicit `## Constraints` and a required-output `## Output`.
  Optional variables use `{{default "..." .var}}`; multi-line input (request,
  scope) travels through `context` rather than `vars`.
- **Lint gate:** `opencode-ci prompt lint --strict prompts/<name>.md` must pass
  and `opencode-ci prompt render --template <name> --no-preamble` must show the
  real prompt before committing.
- **Workflow lint:** `nix shell nixpkgs#actionlint --command actionlint` must
  pass after any `.github/workflows/*.yml` edit.
- **Gate first:** any new workflow runs `command: gate` before the paid step,
  defaults to `plan`/read-only, is `workflow_dispatch` only, and has a
  `confirm-spend` input.
- **No new dependencies, no live network in checks:** prompts only run the
  existing offline suite, docs guard, fixture benchmark and file reads.
- **Keep plans honest:** update the relevant plan file's status line when the
  action lands, and add the action to this index's wiring table if it changes.

## Implementation status

All six prompts are written under `prompts/` and wired: `review-template`,
`fix-ci-template` and `docs-template` in `.github/workflows/opencode-ci.yml`,
and the shared `.github/workflows/opencode-local.yml` dispatch workflow for
`adapter-audit`, `mcp-audit` and `recall-guard`. Prompts pass
`opencode-ci prompt lint --strict prompts/`, render without unresolved
placeholders, workflows pass `actionlint`, and the offline suite passes.
Manual dispatch runs and the maintainer commit of protected paths remain.

## Suggested landing order

1. **Prompt-only overrides** — `research-review`, `test-repair`, `docs-sync`
   (one-line workflow input changes; lowest risk, immediate value).
2. **New dispatch actions** — `adapter-audit`, `mcp-audit`, `recall-guard`
   (shared dispatch workflow, manual plan run reviewed before relying on it).
