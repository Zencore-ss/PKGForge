# Changelog

All notable changes to pkgForge are documented here.

This changelog records changes to the pkgForge project itself. Versions of packages built by pkgForge are recorded in those projects' own changelogs.

## [0.2.0] - 2026-10-25

### Changed
- Separate conventional Debian builds from Termux builds: Debian uses `dpkg-deb --build`, while Termux uses `termux-create-package`.
- Remove version lifecycle commands and SemVer Forge integration from pkgForge so it remains an independent packaging engine.
- Remove release/version-engine settings from the canonical packaging manifest.

### Fixed
- Correct Debian and Termux native toolchain reporting.
- Validate payload sources before invoking either native build path.
- Report both supported Debian-family build profiles accurately.

### Added
- Add focused tests for conventional Debian build staging, native tool invocation, toolchain detection, and artifact collision refusal.
- Add a real `dpkg-deb` package-build and archive-inspection integration test for CI.

### Documentation
- Clarify the independent responsibilities of packaging and version-management engines.
- Correct backend capability and native build documentation.

## [0.1.0] - 2026-10-23

### Added
- Initial canonical JSON manifest, versioned schema, and semantic validation.
- Extensible backend registry and generators for Debian, Arch, RPM, and AppImage.
- Initial Debian-family native build orchestration and artifact inspection.
- Initial companion version adapter, subsequently removed when the engine boundaries were formalized.
- Documentation for manifest structure, architecture, plugins, and version policy.

### Changed
- Established explicit separation between metadata generation, native package builds, artifact inspection, and release/version operations.

### Documentation
- Added repository-wide agent instructions and the pkgForge versioning policy.
