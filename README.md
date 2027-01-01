# pkgForge

**pkgForge** is an independent, extensible software packaging engine. It validates one canonical TOML project manifest, generates native packaging definitions, invokes supported native package builders, and inspects the resulting artifacts.

pkgForge is deliberately separate from version-management and release automation. Its job is to package the version already declared by the project manifest, not calculate versions, manage changelogs, create releases, or synchronize version files. A higher-level tool can coordinate pkgForge with a separate version engine without making either engine dependent on the other.

## Design principles

- Canonical, versioned TOML metadata with `UPPERCASE_SNAKE_CASE` keys.
- Native packaging tools remain responsible for native artifacts.
- Manifest validation, definition generation, package building, and artifact inspection are distinct operations.
- No automatic package installation or execution of generated recipes.
- No silent overwrites of existing generated files or artifacts.
- Backends are independent modules behind a documented plugin interface.
- Preserve existing project layouts unless explicitly asked to change them.

## Quick start

Requires Python 3.11 or newer.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
pkgforge init --guided
pkgforge validate
pkgforge generate
pkgforge build
pkgforge backends
pkgforge doctor --backend debian
pkgforge validate examples/debian.pkgforge.toml
pkgforge build examples/debian.pkgforge.toml --backend debian --output ./dist
pkgforge validate examples/pkgforge-self.pkgforge.toml
# On Arch Linux, as an unprivileged user:
pkgforge doctor --backend arch
pkgforge build examples/pkgforge-self.pkgforge.toml --backend arch --output ./dist
```

See [docs/manifest.md](docs/manifest.md), the [package lifecycle guide](docs/package-lifecycle.md), [the v1 schema](schema/pkgforge-v1.schema.json), [the starter manifest](examples/minimal.pkgforge.toml), the [buildable Debian example](examples/debian.pkgforge.toml), and the [pkgForge self-hosting Arch manifest](examples/pkgforge-self.pkgforge.toml). Third-party backend authors can use the [plugin contract](docs/plugins.md).

## Build a Debian package from a Termux recipe

For a project with one supported top-level `*-termux.yaml` or `*-termux.yml`,
run `pkgforge init` and then `pkgforge build --backend debian`. The imported
target uses Debian even on Termux. Existing generic starters with only
`ENABLED = true` under `TARGETS.DEBIAN` can go straight to the build command.
The recipe is read in memory and the starter stays unchanged. Use the default
`dist/` to keep same-named Termux and Debian archives separate.
See [supported mappings](docs/manifest.md#termux-recipe-discovery).

## Guided Debian and Termux setup

Run `pkgforge init --guided` from the project root to save a single build target.
Without a supported recipe, plain `init` creates a starter. The guide offers the first Python
console script from pyproject.toml and a matching source directory or module.
Confirm the command and paths, or enter `-` to map an existing payload manually.
A directory includes its contents recursively. Select only files intended for
distribution. Type `:quit` to cancel. Saving requires an explicit yes and never
replaces an existing file.

For each runtime dependency, supply its native package name or choose `:pip`
for pure Python wheels. Use a local wheel directory for offline builds. For
pkgForge itself on Termux with the current Python 3.14 requirements:

1. Choose `:pip` for ruamel.yaml, jsonschema and tomli-w.
2. Leave the wheel directory empty for the index, or point to a directory
   containing all six pure wheels.
3. Answer no to transitive resolution because rpds-py requires native code.
4. Enter `attrs jsonschema-specifications referencing` for extra pure packages.
5. Enter `python-rpds-py` for native dependencies.

The guide validates the recipe before saving. It never imports project code
or fetches wheels. Use `pkgforge generate` to review definitions and
`pkgforge build` to stage wheels and inspect the native artifact. A build
also works directly after setup. Existing output files are protected.
Use the dedicated Termux recipe below for the full pkgForge distribution,
including manuals and the package lifecycle hooks.

## Backend implementation status

| Backend | Definition generation | Native build |
|---|---|---|
| Debian / Termux | Debian control metadata and Termux builder manifest | Native `.deb` builds supported through `dpkg-deb` (Debian profile) and `termux-create-package` (Termux profile) |
| Arch Linux | `PKGBUILD`, pacman install script, ALPM hooks, package notes, `.SRCINFO` | Native `makepkg` build and artifact inspection |
| RPM | Starter spec file | Not implemented |
| AppImage | AppDir and AppRun scaffold | Not implemented |
| Flatpak, Snap, Alpine, Python distributions, Windows, macOS, BSD, OCI | Planned | Not implemented |

The Debian backend exposes two profiles and uses different native build paths. Debian stages the payload and control metadata into a temporary package root, then invokes `dpkg-deb --build`. Termux invokes the official `termux-create-package` utility. Both paths inspect the resulting archive with `dpkg-deb`. The Debian profile is exercised with a real `dpkg-deb` build in Ubuntu CI. Arch is also exercised in a real Arch Linux base-devel container: CI builds pkgForge with makepkg, installs it with pacman, checks the CLI/manual page, and removes it with pacman. Broader Debian release coverage and a real Termux environment build also remain outstanding. Mocked Termux subprocess tests validate orchestration, not compatibility with every Termux toolchain version.

## Commands

Validate, inspect, generate and build look for pkgforge.toml in the current directory,
then pkgforge.json. Explicit paths win. With no --backend, the CLI selects the only eligible enabled target or the host
backend on Termux, Debian or Arch. Specify --backend when ambiguous.
On Termux (PREFIX or Python base prefix /data/data/com.termux/files/usr), init,
generate, build and doctor --backend debian default to the termux profile.
Explicit profiles win. For Debian or Termux use --interactive with generate or
build to map each missing runtime dependency. Enter a native package name,
:pip to bundle pure Python wheels, or :quit to cancel. Choices apply to this
invocation only. Output defaults to PACKAGING.OUTPUT_DIRECTORY
relative to the manifest, or dist. Explicit --output paths are relative to the working directory.

- `pkgforge init [PATH] [--guided]`: create a manifest at PATH (default `./pkgforge.toml`) derived from the project's own files, without overwriting. Use a `.toml` path for TOML or an explicit `.json` path for legacy JSON. Values come from the `.forge.toml` master config when present, overlaid on `pyproject.toml` detection, with directory-name defaults as fallback.
- `pkgforge validate [MANIFEST]`: validate manifest structure and warn about missing Debian payloads. A warning preserves exit status 0 and does not certify build readiness.
- `pkgforge inspect [MANIFEST]`: print a concise project summary.
- `pkgforge backends`: list generation and build capabilities.
- `pkgforge doctor [--backend NAME] [--profile debian|termux]`: detect native tools without executing them.
- `pkgforge generate [MANIFEST] [--backend NAME] [--output DIR] [--interactive]`: generate native definition files without running them.
- `pkgforge build [MANIFEST] [--backend debian] [--output DIR] [--interactive]`: build and inspect a Debian-family package.
- `pkgforge build [MANIFEST] --backend arch [--output DIR]`: build and inspect an Arch package using makepkg (must run as an unprivileged user).

Use `pkgforge COMMAND --help` for details.


## Arch Linux packages and lifecycle handling

The Arch backend generates a native PKGBUILD, an optional package .install script, optional ALPM transaction hooks under hooks/, and PACKAGE-NOTES.md. Native builds also retain .SRCINFO in the output directory. The self-hosting pkgForge package also installs the pkgforge(1) manual page under /usr/share/man/man1. The builder requires makepkg, pacman, and bsdtar; it refuses to run as root, does not install dependencies, does not install the resulting package, and validates package metadata and declared payload paths before returning the artifact.

Example target configuration:

```toml
[TARGETS.ARCH]
ENABLED = true
PACKAGE_NAME = "exampleapp"
ARCHITECTURE = "any"
RELEASE = "1"
DEPENDS = [
    "python",
]
MAKEDEPENDS = [
    "python-build",
]
BACKUP = [
    "etc/exampleapp.conf",
]
DATA_FILES = [
    { SOURCE = "bin/example", DESTINATION = "usr/bin/example" },
]

[TARGETS.ARCH.INSTALL_HOOKS]
POST_INSTALL = [
    "systemctl daemon-reload",
]
```

Pacman owns installed package files. Use BACKUP for configuration preservation, install scripts for necessary transaction actions, and ALPM hooks for transaction-triggered maintenance. Do not manually delete package-owned files or user data from removal hooks. Common caches and bytecode are excluded from Arch payload staging by default; additional patterns belong in TARGETS.ARCH.EXCLUDE. See the package lifecycle guide for Debian maintainer scripts, dpkg triggers, Arch hooks, configuration handling, man pages, and service integration.

## Debian and Termux payloads

Set `TARGETS.DEBIAN.PROFILE` to `debian` or `termux`. The CLI defaults to `termux` on Termux and `debian` elsewhere.

- `PACKAGE_NAME`: optional native package name.
- `ARCHITECTURE`: package architecture. Termux accepts `all`, `arm`, `i686`, `aarch64`, or `x86_64`.
- `INSTALLATION_PREFIX`: defaults to `/usr` for Debian and `/data/data/com.termux/files/usr` for Termux. Termux's prefix is enforced.
- `FILES_DIR`: payload root, relative to the manifest directory unless absolute.
- `DATA_FILES`: explicit `SOURCE` and `DESTINATION` mappings. Source paths must resolve inside `FILES_DIR`; destinations are relative to the installation prefix. `FIX_PERMISSIONS` defaults to `true` and normalizes directories/executables to `0755` and regular files to `0644`.
- `DEPENDENCY_MAP`: explicit mapping from canonical runtime dependency identifiers to native package names.

Example:

```toml
[TARGETS.DEBIAN]
ENABLED = true
PROFILE = "debian"
ARCHITECTURE = "all"
FILES_DIR = "package-files"
DEPENDENCY_MAP = [
    { DEPENDENCY = "python", PACKAGE = "python3" },
]
DATA_FILES = [
    { SOURCE = "bin/my-tool", DESTINATION = "bin/my-tool" },
    { SOURCE = "share/my-tool/config.json", DESTINATION = "share/my-tool/config.json" },
]
```

## Installing pkgForge on Termux

From the repository root, build the package and install it using APT. Use the filename produced by your build.

```sh
make termux
apt install ./dist/pkgforge_2.0.0_all.deb
```

The bundled build requires Make, Python, pip and `termux-create-package`. It downloads the pinned wheels into temporary staging and includes them in the archive. APT installs Python, pip and the native `python-rpds-py` dependency. During configuration, pip installs the bundled wheels into a private directory without querying PyPI. Building directly with `termux-create-package packaging/termux/pkgforge.yaml` produces a smaller package that fetches wheels at installation instead. See [package lifecycle](docs/package-lifecycle.md) for recovery and removal.

## Development

```sh
python -m pip install -e '.[dev]'
pytest
ruff check .
mypy src
```

Generation writes text definitions only. The native build paths support Debian/Termux `.deb` packages and Arch `.pkg.tar.*` packages. RPM and AppImage remain generators only. Debian builds reject payload symlinks escaping `FILES_DIR`, preserve in-root symlinks, exclude the output directory from recursive payload copies, preserve supported maintainer/control files, use bounded native-tool timeouts, refuse to overwrite existing artifacts, and never install the resulting package. Review generated recipes before using them. Project licensing has not yet been selected; do not assume a license until one is explicitly added.

## Project standards

See [PROJECT_STANDARDS.md](docs/PROJECT_STANDARDS.md) for the project-specific documentation, packaging, contribution, and validation standards.

### Bundling Python dependencies

Under `[TARGETS.DEBIAN]`, set `PIP_DEPENDENCIES = ["tomli-w>=1.0"]` to bundle
pure Python dependencies during `pkgforge build`. Set `WHEELHOUSE = "wheels"`
for offline builds. See [dependency settings and launcher requirements](docs/manifest.md#python-dependencies-in-debian-and-termux-builds).
