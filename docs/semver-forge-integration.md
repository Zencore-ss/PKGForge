# SemVer Forge integration plan

SemVer Forge is a candidate component, not yet an integrated dependency.

## Proposed boundary

- pkgForge owns canonical project metadata and target-specific package metadata.
- SemVer Forge may own semantic-version analysis and release planning behind an adapter.
- The adapter must not synchronize versions, edit changelogs, commit, or tag during ordinary validation or package generation.
- Release-changing operations require a separate explicit command, a preview/diff, and confirmation.
- The integration must document whether SemVer Forge is imported as a library, invoked as a subprocess, or maintained as a separate installable tool.

## Required follow-up

1. Verify the distribution interface and public Python APIs.
2. Verify configuration schema and precedence, including TOML configuration.
3. Verify JSON synchronization against the pkgForge schema-versioned manifest.
4. Test missing files, dirty Git worktrees, errors, and partial synchronization failure.
5. Resolve dependency/version and license compatibility after inspecting the archive license.
6. Test the adapter with Git operations isolated in temporary repositories.

No SemVer Forge code is copied or called by this initial implementation.
