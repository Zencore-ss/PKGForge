# Canonical metadata manifest (schema version 1)

pkgForge uses UTF-8 JSON. `SCHEMA_VERSION` identifies the supported manifest contract. Top-level JSON objects provide logical sections; JSON does not have separate TOML-style section headers.

## Naming and typing

- Object keys MUST use `UPPERCASE_SNAKE_CASE`.
- JSON types remain meaningful: booleans are `true`/`false`, numbers are numbers, strings are quoted, and lists are arrays in square brackets.
- Required sections are `PROJECT`, `BUILD`, `DEPENDENCIES`, `TARGETS`, and `PACKAGING`. `VERSIONING` and `METADATA` are optional.
- Target-specific fields belong under the appropriate `TARGETS.<BACKEND>` object. Their meanings are backend-specific.
- The packaged JSON Schema provides structural validation; additional semantic checks enforce conventions and cross-field rules.

## Required fields

- `SCHEMA_VERSION`: integer currently equal to `1`.
- `PROJECT.NAME`, `PROJECT.VERSION`, `PROJECT.DESCRIPTION`, `PROJECT.LICENSE`: non-empty strings.
- `BUILD.LANGUAGE`, `BUILD.SYSTEM`: non-empty strings.
- `DEPENDENCIES`: object containing optional `BUILD`, `RUNTIME`, and `OPTIONAL` arrays of non-empty strings.
- `TARGETS`: non-empty object of target configuration objects.
- `PACKAGING`: object.

## Versioning section

`VERSIONING` holds the settings used to generate SemVer Forge configuration, including `TAG_PREFIX`, `REQUIRE_CLEAN`, `BREAKING_CHANGES`, `UNKNOWN_COMMIT`, `MERGE_COMMITS`, `IGNORED_TYPES`, `COMMIT_TYPES`, `COMMIT_VERSION`, `ANNOTATED_TAG`, `NOTES_FILE`, `REQUIRE_CONFIRMATION`, `RELEASE_WHEN_NO_CHANGES`, `TEST_COMMANDS`, `BUILD_COMMANDS`, and `ARTIFACT_PATHS`. Defaults are applied when optional settings are omitted. See [the integration guide](semver-forge-integration.md).

Commands configured under `TEST_COMMANDS` and `BUILD_COMMANDS` may be executed by SemVer Forge during explicitly requested release workflows. Only supply trusted commands. They are not run during metadata validation or packaging definition generation.

## Dependency mapping

Canonical dependency identifiers are not automatically equated with distribution package names. For Debian, runtime dependencies must be mapped through an array of objects under `TARGETS.DEBIAN.DEPENDENCY_MAP`, for example `[{"DEPENDENCY":"pyside6","PACKAGE":"python3-pyside6"}]`. Record keys follow the uppercase naming convention; the actual dependency identifier and native package name are values. Arch dependencies are supplied explicitly in `TARGETS.ARCH.DEPENDS` and `MAKEDEPENDS`. This avoids false assumptions between Python distribution names, import names, and operating-system package names.

## Safe generation behavior

- `init` refuses to overwrite the requested manifest.
- `version init` refuses to overwrite an existing `.semver-forge.toml`.
- `generate` refuses to overwrite existing generated files.
- Generators write text definitions only. No package manager, shell, compiler, downloader, or generated recipe is executed.
- Review all generated definitions. Valid JSON and successful generation do not prove a package recipe is valid or secure.
