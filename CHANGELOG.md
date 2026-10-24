# Changelog

All notable changes to pkgForge are documented here.

This changelog records changes to the pkgForge project itself. Versions of packages built by pkgForge are recorded in those projects' own changelogs.

## [0.1.0] - 2026-10-23

### Added
- Initial canonical JSON manifest, versioned schema, and semantic validation.
- Extensible backend registry and generators for Debian, Arch, RPM, and AppImage.
- Debian-family native .deb build orchestration for Debian and Termux profiles, with archive metadata and payload inspection.
- SemVer Forge companion adapter and CLI forwarding.
- Documentation for manifest structure, architecture, plugins, and SemVer Forge integration.

### Changed
- Established explicit separation between metadata generation, native package builds, artifact inspection, and release/version operations.

### Documentation
- Added repository-wide agent instructions and the pkgForge versioning policy.