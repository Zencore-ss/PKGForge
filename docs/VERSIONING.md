# pkgForge Versioning Policy

This document defines version management for the **pkgForge engine itself** and for projects that pkgForge packages. These are separate version domains and must never be mixed.

## 1. Version authorities

### pkgForge engine

The pkgForge Python distribution version is maintained in:
- `pyproject.toml`: canonical build and release version.
- `src/pkgforge/__init__.py`: runtime version; must match `pyproject.toml`.
- `CHANGELOG.md`: one changelog entry per pkgForge release version.

When changing the pkgForge engine, inspect and synchronize these sources. Search release workflows, documentation, and packaging metadata for any other version references that are intended to track the engine.

### Packages built by pkgForge

Each packaged project has its own canonical `pkgforge.json`. Its package version is:
`PROJECT.VERSION`

The package's version is not the pkgForge engine version. The package's own source metadata, changelog, VCS tags, and native package metadata must be maintained according to that project's policy.

## 2. Semantic versioning

Use the semantic versioning form:

```text
MAJOR.MINOR.PATCH
```

- **PATCH**: backward-compatible bug fixes, documentation corrections, test/lint/config maintenance, and small non-breaking fixes.
- **MINOR**: backward-compatible functionality or user-facing features.
- **MAJOR**: incompatible public API, CLI, manifest/schema, or behavior changes requiring consumers to adapt.

Pre-release identifiers and build metadata may be used only where the applicable package backend and version policy support them. Native package ecosystems can impose additional version syntax constraints. The Debian backend validates Debian version syntax; do not assume every SemVer-valid string is valid in every ecosystem.

## 3. Required version workflow for pkgForge changes

For every meaningful implementation change:

1. Read `AGENTS.md` and this policy.
2. Inspect `pyproject.toml`, `src/pkgforge/__init__.py`, changelog history, release configuration, and all synchronized version references.
3. Select PATCH, MINOR, or MAJOR based on compatibility impact.
4. Update `pyproject.toml` and `src/pkgforge/__init__.py` together.
5. Add exactly one new top-level `CHANGELOG.md` entry dated with the actual change date.
6. Update documentation and release metadata that intentionally reference the engine version.
7. Verify the version values agree and run relevant tests/build metadata checks.

Documentation-only or audit-only changes that do not modify implementation do not automatically require an engine version bump. This repository may choose to record substantial documentation-only work in the changelog without incrementing the version; do not create a duplicate heading for the current version.

## 4. Version workflow for packaged projects

For a package described by `pkgforge.json`:

1. Validate the manifest.
2. Confirm `PROJECT.VERSION` is the package's intended current version.
3. Inspect the project's existing release/tag baseline and commit history.
4. Use SemVer Forge to analyze Conventional Commit history when it is installed and configured.
5. Review the proposed increment and the commits that caused it.
6. Apply the version change only through an explicit operation.
7. Regenerate or synchronize the SemVer Forge configuration if the manifest path or relevant versioning policy changes.
8. Build the package using the updated manifest.
9. Inspect the produced artifact and its embedded native metadata.
10. Keep tagging and publishing separate from package building unless a release workflow explicitly requests them.

Do not increment a package version merely because a build was retried. Do not reuse an existing artifact path by overwriting an earlier package.

## 5. SemVer Forge integration

SemVer Forge is an optional, separately installed companion. pkgForge's adapter generates `.semver-forge.toml` from the canonical JSON manifest. The JSON manifest remains the authority; the TOML file is companion-tool configuration, not a second project manifest.

See [SemVer Forge integration](semver-forge-integration.md) for setup and currently supported forwarding behavior.

Do not assume an automatic update flow is available merely because the companion is installed. Confirm the companion's actual CLI contract and test it before wiring it into pkgForge's build command.

## 6. Changelog policy

The pkgForge engine changelog is `CHANGELOG.md`. A packaged project's changelog belongs to that project and should not be replaced by pkgForge's engine changelog.

Use this format:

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

Include only relevant sections. New entries go at the top. Preserve historical entries and never duplicate a version number.

## 7. Version synchronization checklist

For pkgForge engine releases, verify:
- [ ] `pyproject.toml`
- [ ] `src/pkgforge/__init__.py`
- [ ] `CHANGELOG.md`
- [ ] README and user-facing documentation references, when versioned
- [ ] CI/release workflows and package metadata, when present
- [ ] built wheel and source distribution metadata, when a distribution build is performed

For a package built by pkgForge, verify:
- [ ] `pkgforge.json` → `PROJECT.VERSION`
- [ ] package-specific changelog and version sources, when present
- [ ] SemVer Forge baseline, configuration, and proposed change
- [ ] target-native version syntax and architecture constraints
- [ ] artifact filename and embedded native package metadata
- [ ] no existing artifact is overwritten

## 8. Release safety

A version bump is not itself a release. A package build is not itself a release. A local Git tag is not a remote publication.

Do not:
- create tags implicitly during ordinary builds;
- publish releases or upload artifacts without explicit authorization;
- overwrite artifacts to avoid selecting a new version;
- silently edit `PROJECT.VERSION`;
- claim that a package is released because a local build succeeded.

A future `pkgforge build --update` workflow must be an explicit, reviewable operation. It must preview the old and proposed versions, identify the SemVer Forge analysis, obtain confirmation before modifying the canonical manifest, preserve artifact collision refusal, and handle failed builds without falsely reporting a completed release.