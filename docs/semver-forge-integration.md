# SemVer Forge integration

pkgForge integrates with the separately installed SemVer Forge companion from the uploaded `semver-forge.zip` archive. pkgForge does not copy its source code into this repository. The adapter generates a SemVer Forge configuration from the canonical JSON manifest and invokes the companion CLI without a shell.

## Canonical version source

The canonical version remains `PROJECT.VERSION` in `pkgforge.json`. The generated `.semver-forge.toml` points at that nested JSON field:

```toml
[version]
initial = "1.0.0"
source = { type = "json", file = "pkgforge.json", key = "PROJECT.VERSION" }
```

The TOML file is a generated adapter configuration for the companion tool, not a second canonical project manifest. Configure release policies and optional synchronization targets in the manifest's `VERSIONING` section, then generate the companion configuration.

### Optional synchronization targets

`PROJECT.VERSION` is always the canonical source. Declare additional existing files to synchronize:

```json
"VERSIONING": {
  "SYNC_TARGETS": [
    {"TYPE": "text", "FILE": "VERSION"},
    {"TYPE": "json", "FILE": "package.json", "KEY": "version"},
    {"TYPE": "shell", "FILE": "scripts/version.sh", "KEY": "VERSION"},
    {"TYPE": "debian", "FILE": "debian/control"}
  ]
}
```

Writable types are `text`, `json`, `shell`, and `debian`. JSON uses a dotted object key; shell uses the exact variable name. TOML is read-only and YAML writing is unsupported by SemVer Forge, so pkgForge rejects both. Paths must be relative to the project root and may not escape it. Every target must already exist when synchronization runs. Do not list `pkgforge.json`: it is already the canonical source.

The generated `.semver-forge.toml` receives these targets. Review or remove an existing config before regenerating; `pkgforge version init` intentionally refuses to overwrite it.

## Setup

1. Install pkgForge in the project environment.
2. Extract `semver-forge.zip` from the provided archive.
3. Either install SemVer Forge using its own installation instructions, or set `PKGFORGE_SEMVER_FORGE` to the extracted archive's `bin/semver-forge` launcher. That launcher works from the extracted source tree.
4. From the root of the Git repository, run:

```sh
pkgforge version init
pkgforge version current
pkgforge version next --explain
pkgforge version check
```

The init command refuses to overwrite an existing `.semver-forge.toml`. If you already have SemVer Forge configuration, review it manually rather than expecting pkgForge to replace it.

## Version operations

pkgForge forwards these commands to SemVer Forge: `doctor`, `current`, `status`, `history`, `check`, `verify-tag`, `verify-release`, `validate`, `compare`, `bump`, `next`, `sync`, `release`, and `changelog`.

Examples:

```sh
pkgforge version validate 1.2.3
pkgforge version compare 1.2.3 1.3.0
pkgforge version bump patch
pkgforge version sync --dry-run
pkgforge version release --dry-run
```

These commands preserve SemVer Forge's own safety behavior. In particular, release execution checks for a clean Git worktree, prompts for confirmation unless explicitly authorized according to its settings, can update version metadata/changelog, and creates a local Git tag. It does not publish remotely. A release can execute configured test/build commands; only put trusted commands in `VERSIONING.TEST_COMMANDS` or `VERSIONING.BUILD_COMMANDS`.

Ordinary metadata validation and packaging generation do not invoke SemVer Forge or change versions. Release commands must be requested explicitly.

## Current boundary

- The source of truth is `pkgforge.json` → `PROJECT.VERSION`, validated as SemVer.
- Optional external synchronization files are declared in `VERSIONING.SYNC_TARGETS`.
- pkgForge generates `.semver-forge.toml` once without overwriting existing files.
- SemVer Forge remains an independent companion process.
- Its MIT license remains with its original archive; no SemVer Forge source is copied into pkgForge.
- Native packaging builds, artifact validation, and SemVer Forge release operations are distinct workflows.
