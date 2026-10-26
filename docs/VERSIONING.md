# pkgForge Versioning Policy

pkgForge has two distinct version values. Keep them separate.

## pkgForge engine version

The pkgForge Python distribution version is maintained in:
- `pyproject.toml`: canonical build and distribution version.
- `src/pkgforge/__init__.py`: runtime version; it must match `pyproject.toml`.
- `CHANGELOG.md`: history of changes to the pkgForge engine.

For implementation changes, assess compatibility impact and update the engine version and changelog in the same change set. Do not create tags, publish releases, or upload artifacts without explicit authorization.

## Version of a project being packaged

A project's package version is declared in that project's `pkgforge.json` at `PROJECT.VERSION`. pkgForge validates and passes that value into native package metadata. It does not calculate the next version, inspect commit history for release intent, manage changelogs, synchronize version files, create tags, or publish releases.

Those operations belong to a separate version-management engine. A higher-level orchestrator may coordinate that engine with pkgForge, but pkgForge must remain independently installable and usable without it.

## Semantic versioning guidance

Use `MAJOR.MINOR.PATCH` for the pkgForge engine:
- **PATCH**: backward-compatible bug fixes and maintenance.
- **MINOR**: backward-compatible functionality.
- **MAJOR**: incompatible public API, CLI, manifest/schema, or behavior changes.

Native package ecosystems may impose additional version syntax constraints. A SemVer-valid string is not automatically valid for every native package format. Backend-specific validation remains authoritative.

## Changelog policy

Use one top-level entry per engine version:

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

Include only applicable sections. New entries go at the top. Preserve historical entries and never duplicate a version heading.

## Release safety

A version bump is not itself a release. A package build is not itself a release. A local Git tag is not a remote publication.

Do not:
- change a packaged project's `PROJECT.VERSION` implicitly;
- create tags during ordinary package builds;
- publish releases or upload artifacts without explicit authorization;
- overwrite an existing artifact to avoid selecting a new version;
- claim that a package is released because a local build succeeded.
