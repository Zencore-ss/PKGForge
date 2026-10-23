# Canonical metadata manifest (schema version 1)

pkgForge uses UTF-8 JSON. The schema version is explicit and must be supported by the installed engine. Top-level objects are logical sections; JSON has no separate TOML-style section headers.

## Naming and typing

- Object keys MUST use `UPPERCASE_SNAKE_CASE`.
- JSON types remain meaningful: booleans are `true`/`false`, numbers are numbers, strings are quoted, and lists are arrays.
- Required sections are `PROJECT`, `BUILD`, `DEPENDENCIES`, `TARGETS`, and `PACKAGING`. Optional sections are `VERSIONING` and `METADATA`.
- Unknown top-level sections are rejected to catch spelling errors. Target subkeys are validated by the relevant backend where implemented.
- This first-pass validator is not yet a complete JSON Schema implementation. Strict validation of all nested keys is planned follow-up work.

## Required fields

- `SCHEMA_VERSION`: integer currently equal to `1`.
- `PROJECT.NAME`, `PROJECT.VERSION`, `PROJECT.DESCRIPTION`, `PROJECT.LICENSE`: non-empty strings.
- `BUILD.LANGUAGE`, `BUILD.SYSTEM`: non-empty strings.
- `DEPENDENCIES`: object; recognized dependency groups are arrays of non-empty strings.
- `TARGETS`: non-empty object of target configuration objects.
- `PACKAGING`: object.

## Dependency mapping

Canonical dependency identifiers are not automatically equated with distribution package names. For Debian, runtime dependencies must be explicitly mapped through `TARGETS.DEBIAN.DEPENDENCY_MAP`. Arch dependencies are supplied explicitly in `TARGETS.ARCH.DEPENDS` and `MAKEDEPENDS`. This avoids false assumptions between Python distribution names, import names, and operating-system package names.

## Safe generation behavior

- `init` refuses to overwrite.
- `generate` refuses to overwrite existing output files.
- Generation writes text definitions only. No package manager, shell, compiler, downloader, or generated recipe is executed.
- Review all generated definitions. A valid text file is not proof of a valid or secure package.
- Dependency mappings, entry points, source URLs, licenses, architectures, and install commands must match the actual project.
