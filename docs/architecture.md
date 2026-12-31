# Architecture

## Layers

1. **CLI** parses user intent and reports actionable errors.
2. **Manifest layer** parses TOML or legacy JSON, applies the bundled Draft 2020-12 JSON Schema, rejects duplicate object keys, and applies semantic validation.
3. **Canonical data model** is currently represented by validated Python mappings; a dedicated typed model may follow once field semantics stabilize.
4. **Backend registry** registers built-in generators and discovers trusted third-party Python entry points in `pkgforge.backends`.
5. **Generators** render native recipe files without executing them.
6. **Build runner** invokes supported native ecosystem tools with explicit working directories, bounded timeouts, captured output, and no shell.
7. **Artifact inspection** uses native tools to inspect archive validity, metadata, and declared payload paths.

## Current backend capability

| Backend | Current output | Artifact build |
|---|---|---|
| Debian | Debian control metadata and package staging | Native `.deb` build with `dpkg-deb`; archive metadata and payload inspection |
| Termux | Debian control metadata and `termux-create-package` manifest | Native `.deb` build with `termux-create-package`; archive metadata and payload inspection |
| Arch | `PKGBUILD`, pacman `.install`, ALPM transaction hooks, package notes | Native `makepkg` build, `.SRCINFO` generation, pacman metadata/file-list inspection, archive integrity check |
| AppImage | `AppDir/AppRun` plus scaffold instructions | Not implemented |
| RPM | `packaging/pkgforge.spec` starter | Not implemented |

The Debian profile is exercised with a real `dpkg-deb` build in Ubuntu CI. Arch build orchestration is covered by mocked native-tool tests; a real Arch Linux makepkg build still requires validation on an Arch environment. Debian payload staging rejects escaping symlinks, preserves in-root symlinks and maintainer/control files, normalizes permissions when requested, and excludes the output directory from recursive source copies. Broader Debian release coverage and a real Termux environment build remain unverified. Mocked Termux subprocess tests validate orchestration, not compatibility with every native toolchain version.

## Backend contract

Each backend declares a stable lowercase identifier, description, supported platform labels, and expected generated paths. Its `generate(manifest, output_dir)` method returns the paths it wrote. It must not execute generated commands. Backend-specific data belongs under `TARGETS.<BACKEND>`.

## Version and release boundary

pkgForge reads the package version from `PROJECT.VERSION` and writes it into native package metadata. Version calculation, changelog management, release planning, version-file synchronization, tagging, and publishing belong to a separate version engine. A higher-level orchestrator may coordinate both engines; neither engine may require the other to operate independently.

## Safety invariants

- No silent overwrite.
- No execution during generation.
- No automatic dependency installation.
- No release commits or tags as a side effect of packaging.
- No assumed dependency-name equivalence across ecosystems.
- Explicit output path required.
- Backend platform limitations must be reported honestly.

## Planned extension points

RPM native builds; AppImage packaging; richer dependency relationships; expanded maintainer-file support; explicit per-file mode policies; package signing, provenance, and reproducible-build verification; Alpine, Flatpak, Snap, Python distributions, Windows, macOS, BSD, and OCI backends.
