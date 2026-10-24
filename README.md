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

Generation writes only to the specified output directory. It does not build a package, install dependencies, modify source files, or run generated recipes. Run `pkgforge doctor` to inspect whether the native packaging tools are present; this check does not execute them. The Debian backend builds both its `debian` and `termux` profiles using the official `termux-create-package` utility and `dpkg-deb` for archive, payload, and metadata inspection.

## Canonical manifest

See [docs/manifest.md](docs/manifest.md), [the v1 schema](schema/pkgforge-v1.schema.json), and [the example manifest](examples/minimal.pkgforge.json). Third-party backend authors can use the [plugin contract](docs/plugins.md). JSON objects such as `PROJECT`, `BUILD`, `DEPENDENCIES`, `TARGETS`, `PACKAGING`, and `VERSIONING` provide the named sections. pkgForge does not invent a new syntax.

## Current backend status

| Backend | Current output | Builds artifact |
|---|---|---|
| Debian / Termux | Debian control preview and `termux-create-package` manifest; native `.deb` build and `dpkg-deb` archive/metadata inspection | Both profiles implemented through the shared native builder |
| Arch Linux | Starter `PKGBUILD` | Not implemented |
| RPM | Starter spec file | Not implemented |
| AppImage | AppDir scaffold and AppRun starter | Not implemented |
| Flatpak, Snap, Alpine, Python distributions, Windows, macOS, BSD, OCI | Planned | Not implemented |

Generated definitions are scaffolds and are not proof of a successful package build. The Termux profile can now invoke its native builder and inspect the resulting archive with dpkg-deb; conventional Debian builds and artifact-level checks beyond archive inspection remain pending.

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
- `pkgforge doctor [--backend NAME] [--profile debian|termux]`: check native packaging executables on `PATH` without running them.
- `pkgforge build MANIFEST --backend debian --output DIR`: build and inspect a Debian-family `.deb` using the profile in the manifest.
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

Generation commands only write text definitions and do not execute recipes. The explicit Debian-family build command invokes termux-create-package and dpkg-deb as argument arrays without a shell, uses a timeout, and does not install the package or modify any active system prefix. Both Debian and Termux profiles use the native builder. The SemVer Forge companion executes configured release test/build commands only when its explicit commands are run. Treat those configured commands as trusted code.

Project licensing has not yet been selected. Do not assume a license until one is explicitly added.


## Termux .deb packages

Set `TARGETS.DEBIAN.PROFILE` to `termux` for Termux packages or `debian` for conventional Debian-family packages. Termux packages install below
`/data/data/com.termux/files/usr`; this prefix is enforced by the backend.
The Termux architecture values accepted by the manifest are `all`, `arm`,
`i686`, `aarch64`, and `x86_64`.

Package payload files are declared explicitly. Each `DATA_FILES` item maps a
source path inside `FILES_DIR` to a destination relative to the installation
prefix. Source paths may not escape `FILES_DIR`, and destination paths may not
escape the installation prefix.

Example:

```json
{
  "TARGETS": {
    "DEBIAN": {
      "ENABLED": true,
      "PROFILE": "termux",
      "ARCHITECTURE": "all",
      "FILES_DIR": "package-files",
      "DEPENDENCY_MAP": [
        {"DEPENDENCY": "python", "PACKAGE": "python"}
      ],
      "DATA_FILES": [
        {"SOURCE": "bin/my-tool", "DESTINATION": "bin/my-tool"},
        {"SOURCE": "share/my-tool/config.json", "DESTINATION": "share/my-tool/config.json"}
      ]
    }
  }
}
```

Generate definitions without building:

```sh
pkgforge generate pkgforge.json --backend debian --output ./pkgforge-generated
```

Check the native builder and archive inspector:

```sh
pkgforge doctor --backend debian --profile termux
```

Build and inspect the included sample package:

```sh
pkgforge build examples/termux.pkgforge.json --backend debian --output ./dist
```

The sample manifest maps a documentation payload from
`examples/termux-package-files` into the Termux prefix. It is architecture
independent and does not require runtime dependencies.

The build command invokes `termux-create-package` directly without a shell,
uses a bounded timeout, refuses to overwrite an existing package, and then
runs `dpkg-deb --info`, `--contents`, and `--field` against the resulting archive to inspect its metadata and payload. It does not install the
package or modify the active Termux prefix. Install the official
[termux-create-package](https://github.com/termux/termux-create-package)
utility separately; it is not installed automatically by pkgForge.
