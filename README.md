# pkgForge

**pkgForge** is a cross-platform, extensible software packaging engine. It uses one canonical JSON project manifest and independent backends to generate native packaging definitions. Actual package builds and artifact validation are separate capabilities and are reported honestly.

The project is being developed in phases. The current baseline provides manifest validation, a backend registry, starter generators for Debian, Arch, RPM, and AppImage, and an adapter to the SemVer Forge companion tool.

## Design principles

- Canonical, versioned JSON metadata with `UPPERCASE_SNAKE_CASE` keys.
- Nested JSON objects provide named metadata sections.
- Strict parsing and semantic validation before generation.
- Native packaging tools remain responsible for native artifacts.
- Generating files, building packages, and validating artifacts are distinct operations.
- No silent overwrites, package-manager execution, or release actions as side effects of generation.
- Backends are independent modules behind a documented interface.
- Preserve existing project layouts unless the user explicitly asks to change them.

## Quick start

Requires Python 3.11 or newer.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
pkgforge init ./example-project
pkgforge validate ./example-project/pkgforge.json
pkgforge backends
pkgforge generate ./example-project/pkgforge.json --backend debian --output ./generated
```

Generation writes only to the specified output directory. It does not build a package, install dependencies, modify source files, or run generated recipes. Run `pkgforge doctor` to inspect whether the native packaging tools are present; this check does not execute them.

## Canonical manifest

See [docs/manifest.md](docs/manifest.md), [the v1 schema](schema/pkgforge-v1.schema.json), and [the example manifest](examples/minimal.pkgforge.json). Third-party backend authors can use the [plugin contract](docs/plugins.md). JSON objects such as `PROJECT`, `BUILD`, `DEPENDENCIES`, `TARGETS`, `PACKAGING`, and `VERSIONING` provide the named sections. pkgForge does not invent a new syntax.

## Current backend status

| Backend | Current output | Builds artifact |
|---|---|---|
| Debian | Starter `debian/control` | Not implemented |
| Arch Linux | Starter `PKGBUILD` | Not implemented |
| RPM | Starter spec file | Not implemented |
| AppImage | AppDir scaffold and AppRun starter | Not implemented |
| Flatpak, Snap, Alpine, Python distributions, Windows, macOS, BSD, OCI | Planned | Not implemented |

Generated definitions are scaffolds. They are not yet proof of a native-tool-valid recipe or a successfully built/validated package.

## Semantic versioning

pkgForge can generate a SemVer Forge companion configuration that points to the canonical `PROJECT.VERSION` JSON field. The uploaded SemVer Forge archive must be installed or its launcher provided via `PKGFORGE_SEMVER_FORGE`.

From the root of a Git repository that contains `pkgforge.json`:

```sh
pkgforge version init
pkgforge version current
pkgforge version next --explain
pkgforge version sync --dry-run
pkgforge version release --dry-run
```

Read [the integration guide](docs/semver-forge-integration.md) before performing a release. Release commands can update the manifest and changelog and create local Git tags. They are never invoked as a side effect of package generation.

## Commands

- `pkgforge init PATH`: create an example manifest without overwriting an existing file.
- `pkgforge validate MANIFEST`: validate metadata.
- `pkgforge inspect MANIFEST`: print a summary.
- `pkgforge backends`: list backend capabilities.
- `pkgforge doctor [--backend NAME]`: check native packaging executables on `PATH` without running them.
- `pkgforge generate MANIFEST --backend NAME --output DIR`: generate native definition scaffolds without executing them.
- `pkgforge version init [MANIFEST]`: create the SemVer Forge TOML adapter config without overwriting.
- `pkgforge version COMMAND [ARGS...]`: forward an explicit version operation to SemVer Forge.
- `pkgforge --version`: show the installed pkgForge version.

Use `pkgforge COMMAND --help` for details.

## Development

```sh
python -m pip install -e '.[dev]'
pytest
ruff check .
mypy src
```

## Security and release status

pkgForge currently generates text definitions only. It does not invoke package managers, compilers, generated shell recipes, or downloaders. The SemVer Forge companion executes configured release test/build commands only when its explicit commands are run. Treat those configured commands as trusted code.

Project licensing has not yet been selected. Do not assume a license until one is explicitly added.
