# pkgForge

**pkgForge** is a cross-platform, extensible packaging engine. It uses one canonical JSON project manifest and dedicated backends to generate native packaging definitions and, when explicitly requested, build and validate distributable artifacts.

The project is being developed in phases. Early releases focus on a stable metadata contract, safe file generation, useful diagnostics, and backend boundaries. A backend is not considered complete merely because it can emit a template.

## Design principles

- Canonical, versioned JSON metadata with `UPPERCASE_SNAKE_CASE` keys.
- Strict parsing and semantic validation before generation.
- Existing native build and packaging tools remain responsible for native artifacts.
- Generating files, building packages, and validating artifacts are distinct operations.
- No destructive project changes or release actions without explicit user intent.
- Backends are independent modules behind a documented interface.
- Cross-platform architecture; actual support is reported per backend and environment, never assumed.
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

Generation writes only to the specified output directory. It does not build a package, install dependencies, modify the source project, or run generated scripts.

## Manifest

See [docs/manifest.md](docs/manifest.md) and [examples/minimal.pkgforge.json](examples/minimal.pkgforge.json). The initial format is JSON, not a custom file syntax. Top-level JSON objects act as named sections.

## Backend status

| Backend | Generates definitions | Builds artifact |
|---|---|---|
| Debian | Initial generator | Not implemented yet |
| Arch Linux | Initial PKGBUILD generator | Not implemented yet |
| AppImage | Initial AppDir recipe scaffold | Not implemented yet |\n| RPM | Initial spec-file scaffold | Not implemented yet |
| RPM | Planned | Not implemented |
| Flatpak | Planned | Not implemented |
| Snap | Planned | Not implemented |
| Python wheel/sdist | Planned | Not implemented |
| Windows/macOS/BSD/OCI | Planned | Not implemented |

“Generates definitions” does not mean those definitions have been validated by the ecosystem's native tooling. Native builds and end-to-end artifact tests are future milestones.

## Commands

- `pkgforge init PATH`: create an example manifest without overwriting an existing file.
- `pkgforge validate MANIFEST`: parse and validate metadata.
- `pkgforge inspect MANIFEST`: print a summary.
- `pkgforge backends`: list registered backend capabilities.
- `pkgforge generate MANIFEST --backend NAME --output DIR`: generate backend files without running them.
- `pkgforge --version`: show the installed version.

Use `pkgforge COMMAND --help` for details.

## Development

```sh
python -m pip install -e '.[dev]'
pytest
ruff check .
mypy src
```

## Security model

pkgForge currently generates text files only. It does not execute generated build recipes, install software, fetch sources, or invoke package managers. The future build runner must implement explicit execution boundaries, controlled environments, timeouts, and clear approval semantics before it is enabled.

## License

Project licensing has not yet been selected. Do not assume a license until one is explicitly added.
