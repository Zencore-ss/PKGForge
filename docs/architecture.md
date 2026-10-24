# Architecture

## Layers

1. **CLI** parses user intent and reports actionable errors.
2. **Manifest layer** parses JSON, applies the bundled Draft 2020-12 JSON Schema, rejects duplicate object keys, and applies semantic validation.
3. **Canonical data model** is currently represented by validated Python mappings; a dedicated typed model may follow once field semantics stabilize.
4. **Backend registry** registers built-in generators and discovers trusted third-party Python entry points in `pkgforge.backends`.
5. **Generators** render native recipe files without executing them.
6. **Build runner (future)** invokes ecosystem tools under explicit policies, controlled working directories, timeouts, captured output, and approval boundaries.
7. **Artifact validation (future)** uses native validators and artifact inspection rather than treating successful generation as success.

## Current backend capability

| Backend | Current output | Artifact build |
|---|---|---|
| Debian / Termux | Debian control preview and native `termux-create-package` manifest | Native `.deb` build for Debian and Termux profiles; `dpkg-deb` validates archive, payload listing, and metadata |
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

Conventional Debian native builds; controlled build/test execution with explicit command allowlists, timeouts, environment policy, output capture, and approval boundaries; native tool capability detection; Alpine, Flatpak, Snap, Python distributions, Windows, macOS, BSD, and OCI backends; artifact inspection, checksums, signatures, provenance, and reproducible-build verification. SemVer Forge is connected through a separate companion-process adapter described in `semver-forge-integration.md`.
