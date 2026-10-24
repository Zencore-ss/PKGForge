# Development Guide

## Repository setup

pkgForge requires Python 3.11 or newer.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
```

## Project layout

- `src/pkgforge/`: engine, CLI, manifest handling, version adapter, and backend implementations.
- `src/pkgforge/backends/`: built-in backends.
- `schema/`: canonical JSON Schema source.
- `src/pkgforge/schemas/`: packaged schema copy.
- `tests/`: automated tests.
- `docs/`: architecture, manifest, plugin, development, and release/version documentation.
- `examples/`: sample manifests and payloads.

## Before implementation

Read `AGENTS.md`, then inspect the relevant code, schema, tests, dependency declarations, and docs. Keep changes scoped. The archive/preservation guidance in AGENTS.md applies even where no archive directory currently exists.

## Validation

Run the focused test module first, then broader project checks:

```sh
pytest
ruff check .
mypy src
python -m build
python -m twine check dist/*
```

A command should only be reported as passed if it actually ran successfully. Native backend integration requires the actual native tools; mocked subprocess tests validate orchestration but do not replace a real package build.

## Manifest/schema changes

When adding or changing canonical fields:
1. Update both schema copies: `schema/pkgforge-v1.schema.json` and `src/pkgforge/schemas/pkgforge-v1.schema.json`.
2. Update manifest semantic validation.
3. Add positive and negative tests.
4. Update `docs/manifest.md` and relevant examples.
5. Preserve uppercase snake case for canonical JSON keys.

## Backend changes

Keep backend generation separate from native build orchestration. Use the native ecosystem tool for actual package creation. Validate inputs and payload paths before subprocess execution. Include clear missing-tool, timeout, and nonzero-exit diagnostics. Do not install built artifacts as part of build validation.

## Release/version changes

Follow [VERSIONING.md](VERSIONING.md). pkgForge engine version is controlled by `pyproject.toml` and synchronized with `src/pkgforge/__init__.py`. Packaged projects have their own `pkgforge.json` → `PROJECT.VERSION` and may use the SemVer Forge companion.

## Pull request/change hygiene

Keep changes reviewable. Include tests and docs where appropriate, inspect the final diff, and state unverified behavior explicitly. Do not rewrite history or discard user work.