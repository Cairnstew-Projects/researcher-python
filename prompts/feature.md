---
name: feature
description: Recommend new features, then implement the single best small, verifiable candidate
agent: build
---
## Task

Recommend new features for this project, then implement the single best
candidate that is small, safe, and verifiable. This is a scholarly research
pipeline, not a rewrite.

- Scope: {{default "the whole project" .scope}}
- Mode: {{default "plan" .mode}}

In `plan` mode, make no edits: return the ranked recommendations and the
selected candidate with a proposed plan. In `apply` mode, implement only the
selected candidate and keep the change as small as the feature allows.

## Survey

Before recommending, establish the facts:

1. Read `README.md`, `AGENTS.md`, `pyproject.toml`, and the package layout
   under `researcher_python/`.
2. Read the tests under `tests/` and the CI workflows.
3. Identify the project's stated scope and the gaps a user would notice:
   missing CLI flags, output formats, source-adapter behaviour, screening and
   citation workflows, error handling, MCP tool ergonomics, caching, or
   documentation.
4. Do not propose features that need a new external service, a paid API, a
   live network dependency, or a product decision the maintainer has not made.

## Recommend

Return three to five ranked candidates under `## Recommendations`. For each:

- one sentence of user value;
- the smallest implementation surface;
- the test that proves it;
- the risk, or the reason to defer.

Pick exactly one under `## Selected`:

- it must be implementable in this repository without new dependencies;
- it must be bounded: one command, one format, one source or export path, or
  one bug-adjacent improvement;
- it must have a regression test that fails before the change.

## Implement

In `apply` mode:

- Implement only the selected feature.
- Add or update the narrowest tests; keep the suite offline and deterministic.
- Run the project's own checkers:
  `uv run python -m pytest tests/ -q`.
- Reference the selected feature in the change summary.

## Constraints

- Do not change behaviour unrelated to the selected feature.
- Do not reformat code you did not touch.
- Do not delete or weaken tests, skip checks, or loosen a linter.
- Do not read or write secrets, credentials, or CI environment files.
- Do not add a dependency unless the feature requires it; justify it.
- Stop and report if the selected feature needs a product decision.

## Output

Return, in this order:

1. `## Recommendations` — ranked candidates with value, surface, test, risk.
2. `## Selected` — the chosen feature and why.
3. `## Changes` — files changed and why, or `none` in `plan` mode.
4. `## Verification` — each command run and its result.
5. `## Follow-ups` — deferred candidates and open questions.
