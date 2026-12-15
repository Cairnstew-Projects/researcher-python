# AGENTS.md — researcher-python

Guidance for any agent working in this repository. Read this before editing.

## What this project is

A unified scholarly research pipeline: search several scholarly APIs, merge
records into one `Paper` per work, screen and snowball results, build citation
matrices and bibliographies, and hand off a screened set to a writing phase.
The same surface is reachable from the library, the `researcher-python` console
script, `python -m researcher_python`, and the MCP server.

## Commands

```bash
nix develop                       # the only supported dev environment
nix develop --command pytest tests/ -q
just test                         # offline suite
just check                        # nix flake check
just ci                           # lock check, actionlint, flake check, build
```

`just lock` refreshes `uv.lock` after a `pyproject.toml` change. Python,
pytest and runtime dependencies come from the flake, not the host. Inside the
dev shell, do not use `uv run` — uv2nix already provides the venv.

## Invariants

1. **Offline by default.** Tests must not hit the network; live probes live in
   `scripts/verify_live.py` and are run manually.
2. **One dependency source.** Runtime dependencies belong in `pyproject.toml`;
   `uv.lock` is generated, and no Nix file carries a dependency list.
3. **New sources are modules.** Add `researcher_python/sources/<name>_source.py`
   with its capabilities and one `_REGISTRY` entry; do not grow `base.py` into a
   grab bag.
4. **New MCP tools are thin delegates.** A `_tool_*` function holds the logic,
   one `@server.tool()` registration exposes it, and `TOOLS` lists its name.
5. **Docs are drift-guarded.** `tests/test_docs.py` checks that subcommands,
   env keys and the public API stay documented; update `README.md` with the
   code.
6. **Protected automation.** `.github/`, `.opencode-ci.json`, `prompts/` and
   `opencode.json` are restored by opencode-ci before it commits. Do not edit
   them to relax checks.
7. **Secrets stay in `.env`.** Never commit environment files or local API
   keys; `.env.example` documents the required keys.

## Style

- Python 3.11+; standard library + the dependencies already in `pyproject.toml`.
- Keep modules focused: one concept (source, pipeline stage, export format) per
  module, with narrow helpers.
- User-facing failures raise a `ResearcherError` subclass; the CLI prints one
  line and maps `ConfigurationError` to exit 2.
- Do not add a runtime dependency unless the feature needs it and justify it.

## Gotchas

- `nix flake check --no-build` does not catch an untracked module; `just
  preflight` does.
- `Bio.Entrez` stores `email`/`tool`/`api_key` process-globally, so two
  `PubMedSource` instances with different settings clobber each other.
- Semantic Scholar keyless requests are frequently HTTP 429.
- `research-out/` is local output and gitignored; do not hand-edit it as source.
