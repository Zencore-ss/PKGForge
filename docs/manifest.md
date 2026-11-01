# Canonical metadata manifest (schema version 1)

pkgForge uses UTF-8 JSON. `SCHEMA_VERSION` identifies the supported manifest contract. JSON objects provide named sections; JSON does not have TOML-style section headers.

## Naming and typing

- Object keys MUST use `UPPERCASE_SNAKE_CASE`.
- JSON types remain meaningful: booleans are `true`/`false`, numbers are numbers, strings are quoted, and lists are arrays.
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

```json
[
  {"DEPENDENCY": "pyside6", "PACKAGE": "python3-pyside6"}
]
```

Arch dependencies are supplied explicitly in `TARGETS.ARCH.DEPENDS` and `MAKEDEPENDS`. This avoids false assumptions between Python distribution names, import names, and operating-system package names.

## Debian and Termux target fields

The Debian backend uses `TARGETS.DEBIAN.PROFILE` to select `debian` or `termux`. The default is `debian`.

- `PROFILE`: `debian` or `termux`.
- `PACKAGE_NAME`: optional explicit native package name.
- `ARCHITECTURE`: package architecture. Termux accepts `all`, `arm`, `i686`, `aarch64`, or `x86_64`.
- `INSTALLATION_PREFIX`: defaults to `/usr` for Debian and `/data/data/com.termux/files/usr` for Termux. Termux's prefix cannot be overridden.
- `FILES_DIR`: root directory for payload source paths; defaults to the directory containing the manifest when building.
- `DATA_FILES`: array of `SOURCE` and `DESTINATION` mappings, with optional `FIX_PERMISSIONS` (defaults to `true`). Sources must stay inside `FILES_DIR`; nested symlinks escaping that root are rejected and in-root symlinks are preserved. Destinations are relative to the installation prefix. Permission normalization sets directories and executable files to `0755`, and regular files to `0644`.
- `DEPENDENCY_MAP`: explicit mapping from canonical dependency identifiers to native package names.
- `PRIORITY`: Debian package priority, defaulting to `optional`.

Debian builds also copy supported maintainer/control files (`conffiles`, `config`, `triggers`, `preinst`, `postinst`, `prerm`, `postrm`, `templates`, `shlibs`, and `symbols`) from the root of `FILES_DIR` into the package's `DEBIAN` directory. Such files must be regular files, not symlinks.\n\n## Safe generation and building

- `init` refuses to overwrite the requested manifest.
- `generate` refuses to overwrite existing generated files.
- Generation writes text definitions only and never executes generated recipes.
- The explicit `build` command invokes the selected native packaging tool; it does not install the resulting package.
- Review generated definitions. Valid JSON and successful generation do not prove a package recipe is valid or secure.
