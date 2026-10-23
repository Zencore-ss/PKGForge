# Architecture

## Layers

1. **CLI** parses user intent and reports actionable errors.
2. **Manifest layer** parses JSON and applies schema-version and semantic validation.
3. **Canonical data model** is currently represented by validated Python mappings; a dedicated typed model may follow once field semantics stabilize.
4. **Backend registry** discovers independent generators behind the `Backend` contract.
5. **Generators** render native recipe files without executing them.
6. **Build runner (future)** invokes ecosystem tools under explicit policies, controlled working directories, timeouts, captured output, and approval boundaries.
7. **Artifact validation (future)** uses native validators and artifact inspection rather than treating successful generation as success.

## Current backend capability

| Backend | Current output | Artifact build |
|---|---|---|
| Debian | `debian/control` starter; dependency mappings must be explicit | Not implemented |
| Arch | `PKGBUILD` starter; commands are user-supplied manifest strings and never executed by pkgForge | Not implemented |
| AppImage | `AppDir/AppRun` plus scaffold instructions | Not implemented |
| RPM | `packaging/pkgforge.spec` starter | Not implemented |

All generated definitions contain TODOs or limitations where project-specific data is required. Review before use. Emission does not imply native format validation.

## Backend contract

Each backend declares a stable lowercase identifier, description, supported platform labels, and expected generated paths. Its `generate(manifest, output_dir)` method returns the paths it wrote. It must not execute generated commands. Backend-specific data belongs under `TARGETS.<BACKEND>`.

## Safety invariants

- No silent overwrite.
- No execution during generation.
- No automatic dependency installation.
- No release commits or tags as a side effect of packaging.
- No assumed dependency-name equivalence across ecosystems.
- Explicit output path required.
- Backend platform limitations must be reported honestly.

## Planned extension points

Schema validation and migrations; native tool capability detection; controlled build/test execution; Alpine, Flatpak, Snap, Python distributions, Windows, macOS, BSD, and OCI backends; SemVer Forge adapter; checksums, provenance, signing, and reproducible-build verification.
