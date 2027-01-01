# Canonical metadata manifest (schema version 1)

`pkgforge init` creates UTF-8 `pkgforge.toml`. Keep `SCHEMA_VERSION = 1` above the first table. Use `[PROJECT]` with a quoted `VERSION` for SemVer Forge discovery.

Paths ending in `.toml` use TOML. Other paths retain legacy JSON behavior for reading and initialization. Both formats use the same schema after parsing. To migrate, preserve custom fields when converting the manifest, validate the new file with `pkgforge validate pkgforge.toml`, and update any configured sync target to type `toml`, file `pkgforge.toml`, key `PROJECT.VERSION`. Initialization derives fresh metadata and does not import a legacy manifest.

## Naming and typing

- Object keys MUST use `UPPERCASE_SNAKE_CASE`.
- TOML types remain meaningful: booleans are `true`/`false`, numbers are numbers, strings are quoted, and lists are arrays.
- Required sections are `PROJECT`, `BUILD`, `DEPENDENCIES`, `TARGETS`, and `PACKAGING`. `METADATA` is optional. `VERSIONING` is accepted as legacy v1 metadata for compatibility, but pkgForge does not interpret it or manage versions/releases.
- Target-specific fields belong under the appropriate `TARGETS.<BACKEND>` object.
- The packaged JSON Schema provides structural validation; semantic and backend checks enforce cross-field rules.

## Required fields

- `SCHEMA_VERSION`: integer currently equal to `1`.
- `PROJECT.NAME`, `PROJECT.VERSION`, `PROJECT.DESCRIPTION`, `PROJECT.LICENSE`: non-empty strings.
- `BUILD.LANGUAGE`, `BUILD.SYSTEM`: non-empty strings.
- `DEPENDENCIES`: object containing optional `BUILD`, `RUNTIME`, and `OPTIONAL` arrays of non-empty strings.
- `TARGETS`: non-empty object of target configuration objects.
- `PACKAGING`: object.

`PROJECT.VERSION` is the version of the project being packaged. pkgForge reads and writes package metadata from that value; it does not calculate versions or perform release management. Version calculation and release lifecycle operations belong to a separate engine.

## Dependency mapping

Canonical dependency identifiers are not automatically equated with distribution package names. For Debian, runtime dependencies must be mapped through `TARGETS.DEBIAN.DEPENDENCY_MAP`, for example:

```toml
[[TARGETS.DEBIAN.DEPENDENCY_MAP]]
DEPENDENCY = "pyside6"
PACKAGE = "python3-pyside6"
```

Arch dependencies are supplied explicitly in `TARGETS.ARCH.DEPENDS` and `MAKEDEPENDS`. This avoids false assumptions between Python distribution names, import names, and operating-system package names.

## Debian and Termux target fields

The Debian backend uses `TARGETS.DEBIAN.PROFILE` to select `debian` or `termux`. The CLI defaults to `termux` on Termux and `debian` elsewhere.

- `PROFILE`: `debian` or `termux`.
- `PACKAGE_NAME`: optional explicit native package name.
- `ARCHITECTURE`: package architecture. Termux accepts `all`, `arm`, `i686`, `aarch64`, or `x86_64`.
- `INSTALLATION_PREFIX`: defaults to `/usr` for Debian and `/data/data/com.termux/files/usr` for Termux. Termux's prefix cannot be overridden.
- `FILES_DIR`: root directory for payload source paths; defaults to the directory containing the manifest when building.
- For Termux directory sources, set `RECURSIVE = true` on the mapping. It defaults to false. The builder checks nested symlinks and excludes the output directory. Debian already copies directories recursively.
- `DATA_FILES`: array of `SOURCE` and `DESTINATION` mappings, with optional `FIX_PERMISSIONS` (defaults to `true`). Sources must stay inside `FILES_DIR`; nested symlinks escaping that root are rejected and in-root symlinks are preserved. Destinations are relative to the installation prefix. Permission normalization sets directories and executable files to `0755`, and regular files to `0644`.
- `DEPENDENCY_MAP`: explicit mapping from canonical dependency identifiers to native package names.
- `PRIORITY`: Debian package priority, defaulting to `optional`.

Debian builds also copy supported maintainer/control files (`conffiles`, `config`, `triggers`, `preinst`, `postinst`, `prerm`, `postrm`, `templates`, `shlibs`, and `symbols`) from the root of `FILES_DIR` into the package's `DEBIAN` directory. Such files must be regular files, not symlinks.\n\n## Arch Linux target fields

The Arch backend generates a PKGBUILD and can build a native package with makepkg. Its target-specific fields include:

- PACKAGE_NAME, ARCHITECTURE, and RELEASE for native package identity.
- DEPENDS, MAKEDEPENDS, OPTDEPENDS, CONFLICTS, PROVIDES, REPLACES, and GROUPS for pacman metadata.
- SOURCES and SHA256SUMS for makepkg source inputs. SHA256SUMS must have one SHA-256 digest or SKIP entry per source. Prefer real digests; SKIP disables source integrity verification.
- PREPARE_COMMANDS, BUILD_COMMANDS, CHECK_COMMANDS, and PACKAGE_COMMANDS for explicit PKGBUILD function bodies. These are trusted shell code and execute during makepkg builds.
- FILES_DIR and DATA_FILES for local payload staging. SOURCE paths must remain inside FILES_DIR; DESTINATION paths are relative to the package filesystem root. FIX_PERMISSIONS defaults to true. STAGE_ONLY stages source material for a build command without automatically copying it into the final package.
- EXCLUDE for additional build-time path patterns. Common VCS directories, Python bytecode/caches, virtual environments, and build output are excluded by default.
- BACKUP for configuration paths relative to the package filesystem root. Pacman uses this metadata to preserve modified configuration during upgrades and removals.
- INSTALL_HOOKS for pacman install-script functions: PRE_INSTALL, POST_INSTALL, PRE_UPGRADE, POST_UPGRADE, PRE_REMOVE, and POST_REMOVE. Each value is an array of shell commands executed as root by pacman.
- ALPM_HOOKS for transaction hooks. Each hook defines NAME, DESCRIPTION, WHEN, OPERATION, TYPE, TARGET, and EXEC, with optional ABORT_ON_FAIL and NEEDS_TARGET flags. EXEC must be an absolute command path.

The native Arch builder requires makepkg, pacman, and bsdtar and must run as an unprivileged user. It generates .SRCINFO, builds with makepkg without --syncdeps, inspects package metadata and the file list, and retains PKGBUILD, .install, ALPM hook files, .SRCINFO, and PACKAGE-NOTES.md beside the artifact. It never installs the package.

The self-hosting example at examples/pkgforge-self.pkgforge.toml builds pkgForge's Python wheel and installs that wheel into the package staging root. Its LICENSE value is currently "unknown" because the repository does not yet declare a project license; that must be resolved before publishing the package.

## Safe generation and building

- `init` derives the manifest from the project's own files and refuses to overwrite the requested manifest. The `.forge.toml` master config at the project root takes precedence for shared `[project]` metadata, overlaid on `pyproject.toml` detection; each forge keeps its own config for forge-specific settings.
- `generate` refuses to overwrite existing generated files.
- Generation writes text definitions only and never executes generated recipes.
- The explicit `build` command invokes the selected native packaging tool; it does not install the resulting package.
- Review generated definitions. Valid TOML and successful generation do not prove a package recipe is valid or secure.

## Python dependencies in Debian and Termux builds

Each runtime string must match a native DEPENDENCY_MAP entry or a PIP_DEPENDENCIES
entry exactly, including version constraints. Never put the same requirement in
both. The following example assumes the runtime array includes "tomli-w>=1.0".

```toml
[TARGETS.DEBIAN]
PROFILE = "termux"
PIP_DEPENDENCIES = ["tomli-w>=1.0"]
WHEELHOUSE = "wheels"
PIP_NO_DEPS = false
DEPENDS = ["python-rpds-py"]
```

- PIP_DEPENDENCIES is an optional array of Python distribution requirements.
  The default is empty. Names, extras and ordinary version comparisons are
  supported. Paths, URLs, pip options and environment markers are rejected.
  Additional entries can supply transitive dependencies.
- WHEELHOUSE is an optional directory relative to the manifest or an absolute
  directory. When supplied, pip searches there with the index disabled. Otherwise
  pip can contact its index. Use a trusted directory with reviewed wheels.
- PIP_NO_DEPS defaults to false. Setting it to true disables pip's transitive
  dependency resolution. List all required pure Python packages explicitly and
  use DEPENDS for native dependencies. Both options require PIP_DEPENDENCIES.
- DEPENDS is an optional array of additional native package names, empty by
  default. Bundling automatically adds python on Termux or python3 on Debian.

Generate writes a requirements preview without contacting pip. Use pkgforge
build to include the dependencies. Running the generated native recipe on its
own skips this staging step. The builder requires pip in its Python environment.
It stages platform-independent wheels under lib/<package>/deps below the
installation prefix. Use a launcher that adds this directory to the Python
import path. The package manager owns those files. No global pip install runs.
Native extensions need an explicit platform package. Missing compatible wheels
fail the build. Build for the same Python environment as the deployment target.

### Optional Python command

Set `TARGETS.DEBIAN.PYTHON_ENTRY_POINT = "demo.cli:main"` and
`BUILD.ENTRY_POINT = "demo"` to generate an executable `bin/demo`.
Map your Python source package to `lib/<package>/app/demo` with DATA_FILES.
The launcher uses isolated Python, adds the private app and deps directories,
and calls the named function with no arguments. The function can use sys.argv.
Use `pkgforge build` to include the launcher. Without PYTHON_ENTRY_POINT
you supply your own launcher. The entry point is never run during generation.

### Debian file commands

Each file in `TARGETS.DEBIAN.DATA_FILES` can set `EXECUTABLE = true` to install
with mode 0755 and `COMMAND_ALIASES = ["short"]` to create relative links in
the prefix's bin directory. Both are optional and apply only to regular files.
Names start with an ASCII letter or digit and otherwise allow letters, digits,
dots, underscores, plus and minus. Aliases must be unique and cannot replace
other commands. Termux receives the equivalent perm and symlink_destinations.

### Termux recipe discovery

Plain init translates a single top-level *-termux.yaml or *-termux.yml to a
Debian profile, even on Termux. Guided init bypasses discovery. Generate and
build also discover in memory for an enabled Debian target containing only
ENABLED and optionally PROFILE = "debian". Explicit Termux profiles and
custom targets retain their configured behavior.

Supported recipes declare Architecture all, a package name, and data_files
with relative sources, optional source_recurse, modes 644 or 755, and bin/
symlink_destinations. No maintainer scripts are imported. The supported
Depends list is python (translated to python3), python3, bash, zsh, perl
and coreutils. Bash and Zsh shebangs add their interpreters. Python 3
site-packages payloads move to lib/PACKAGE/app for a single two-line sh
wrapper executing python -m module "$@" backed by a top-level main function.
This is a limited translation. Review the generated manifest for runtime
requirements and platform-specific code. Unsupported dependencies and
ambiguous recipes require guided setup.
