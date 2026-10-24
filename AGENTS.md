# AGENTS.md

This file defines the operating rules for AI agents, coding assistants, automation, and human contributors working in pkgForge.

The governing principle is simple: make the smallest responsible change that fully satisfies the request, preserve existing work, update version metadata and documentation when implementation changes, and never claim unverified results.

## 1. Project identity

pkgForge is a cross-platform software packaging engine. It maintains one canonical JSON project manifest and delegates native package creation to the appropriate ecosystem tools.

Core goals:
- Maintain a versioned, validated canonical JSON manifest.
- Generate native packaging definitions through independent backends.
- Keep generation, native building, artifact validation, and release operations distinct.
- Preserve project source, configuration, history, and user work.
- Prefer reliable, testable implementation over scaffolding presented as finished functionality.

## 2. Scope control and preservation

Before changing files:
1. Read this file and the relevant documentation.
2. Inspect the actual implementation, manifest/schema, tests, dependency metadata, version sources, and Git state relevant to the task.
3. Identify the smallest change that completes the request.
4. Record material uncertainties rather than guessing.

Do not perform unrelated refactors, renames, architecture changes, dependency replacements, formatting churn, or deletion. A rewrite requires explicit user authorization or evidence that a minimal repair is not reasonably possible. Explain the reason, affected files, preserved behavior, and migration/rollback considerations before a consequential rewrite.

Do not delete historical or potentially useful code casually. If archiving is appropriate and the repository has an archive convention, preserve provenance and update its index.

## 3. Canonical manifest contract

- `pkgforge.json` is the canonical project packaging manifest.
- It is UTF-8 JSON validated against a versioned JSON Schema and semantic rules.
- Canonical object keys use `UPPERCASE_SNAKE_CASE`; values use normal JSON types.
- Do not create a competing canonical manifest or silently duplicate authoritative metadata.
- The project version is `PROJECT.VERSION`.
- Native backend formats are generated outputs and may use the field naming required by their native tools.
- Do not infer operating-system package names from Python import names or distribution names. Require explicit mappings where needed.

Read `docs/manifest.md` before changing manifest behavior or schema.

## 4. Backend and native-build boundaries

- Backend generation must not imply that a native package has been built.
- Native package tools remain responsible for native artifact creation.
- Do not install generated packages as a side effect of building.
- Do not execute generated shell recipes as a side effect of generation.
- Execute subprocesses with argument arrays, explicit working directories, bounded timeouts, captured diagnostics, and no shell unless a documented, justified exception exists.
- Validate payload paths and metadata before invoking native tools.
- Do not overwrite existing generated files or artifacts unless the user explicitly requests a separately designed replacement operation.
- Preserve the current default collision refusal behavior.
- Do not add an `--update` or force-overwrite behavior that silently changes a version or artifact. Version-update workflows must be explicit, reviewable, and separately tested.

Read `docs/architecture.md`, `docs/manifest.md`, and the relevant backend implementation before modifying engine boundaries.

## 5. Semantic versioning is mandatory for implementation changes

Every meaningful implementation change must have its version impact assessed and recorded in the same change set.

### Version authority

For the pkgForge Python distribution, `pyproject.toml` is the build/release version source. `src/pkgforge/__init__.py` must remain synchronized with it.

For a packaged project described by a separate `pkgforge.json`, that project's canonical version is `PROJECT.VERSION`. Never confuse pkgForge's own development version with the version of a package that pkgForge builds.

### SemVer policy

Use `MAJOR.MINOR.PATCH`:
- PATCH: bug fixes, documentation corrections, lint/test/configuration fixes, and non-breaking maintenance.
- MINOR: backward-compatible features or new user-visible workflows.
- MAJOR: incompatible manifest/schema/API behavior or other breaking changes.

Pre-release and build metadata must follow the repository's accepted version contract. Do not invent a version or silently downgrade a version.

### Required process

For implementation changes:
1. Inspect all version sources and release references before editing.
2. Determine the appropriate SemVer impact from the actual change.
3. Update the canonical version source and synchronized runtime version.
4. Append one changelog entry for the new version.
5. Update relevant version documentation and release metadata.
6. Verify that version references agree.
7. Run available tests and packaging checks.

SemVer Forge is the preferred automation companion where installed and configured. Read `docs/VERSIONING.md` and `docs/semver-forge-integration.md` before using or changing its adapter. Do not assume an unverified companion CLI option or command exists.

Audit-only work that does not modify implementation does not require a version bump. Do not create tags, publish releases, push artifacts, or perform remote release actions unless explicitly requested.

## 6. Changelog is mandatory

For each implementation version bump, prepend one entry to `CHANGELOG.md`:

```markdown
## [x.y.z] - YYYY-MM-DD

### Added
- ...

### Changed
- ...

### Fixed
- ...

### Security
- ...

### Documentation
- ...
```

Include only applicable sections. Preserve all previous entries. Never duplicate a version heading. Use the actual work date, not a guessed date.

## 7. Documentation requirements

Keep documentation aligned with actual behavior. Update relevant files when changing:
- manifest fields or schema;
- backend generation or native build behavior;
- CLI commands and options;
- dependencies or supported Python versions;
- architecture, plugins, safety boundaries, or release/version workflows.

Do not document planned behavior as implemented. Clearly label supported, experimental, planned, and unverified capabilities.

## 8. Testing and validation

Run the most relevant available checks. Typical project checks include:

```sh
pytest
ruff check .
mypy src
python -m build
python -m twine check dist/*
```

Only run commands whose dependencies are available and whose side effects are understood. Use targeted tests first, then broader checks where practical.

For native package backends, distinguish mocked tests from real native toolchain integration tests. Do not describe a mocked build as proof that a real ecosystem package was built successfully.

Never claim tests, builds, artifact inspection, CI, or release validation passed unless the result was observed. State unavailable checks plainly.

## 9. Security and execution safety

Treat manifests, paths, plugin entry points, generated recipes, and configured release commands as inputs requiring validation.

- Do not use `shell=True` casually.
- Do not execute arbitrary generated recipes during generation.
- Do not install packages or modify active system prefixes during build validation.
- Validate filesystem paths against their declared roots.
- Avoid logging secrets, credentials, or sensitive environment values.
- Treat third-party backend plugins as executable code and document that trust boundary.
- Keep destructive, publishing, tagging, and release actions explicit.

## 10. Git safety

Never reset user work, discard uncommitted changes, rewrite history, force-push, amend commits, delete branches, or delete files unless the user specifically requests that operation.

Do not suggest rebasing as a routine workflow. Keep commits focused and reviewable. Never claim a Git operation succeeded without observing its result.

## 11. Required completion report

Report:
- what changed;
- files changed;
- pkgForge version before and after when implementation changed;
- changelog/version documentation updates;
- tests and checks actually run, including results;
- checks not run and why;
- remaining limitations or unverified behavior.

Editing files alone is not proof of completion. Preserve failures and uncertainty in the report.

## 12. Task workflow

1. Read the request and repository rules.
2. Perform a read-only inspection of relevant code and files.
3. Identify scope, version impact, tests, and documentation.
4. Implement the smallest complete change.
5. Update tests and documentation.
6. Update version metadata and changelog for implementation changes.
7. Inspect the diff for unintended modifications.
8. Run relevant checks.
9. Report the exact evidence and remaining work.

Treat pkgForge as production software.