# Changelog

## [2.1.0]

### Features

- bundle verified Python wheels with make termux (68d98a37)

### Fixes

- include ruamel.yaml in runtime dependencies and CI (805d803b)
- install hash-verified runtime dependencies privately on configuration (6758e473)
- synchronize the package version through SVF and validate the manifest (d7ac4a90)
- declare the pkgforge manual page only once (60d229c3)

### Maintenance

- version bump (23167b2d)


## [2.0.0]

### Breaking Changes

- default pkgforge init to TOML and retain legacy JSON support (d55cc1ff)

### Maintenance

- sync the version (17b1dfe4)


## [1.3.0]

### Features

- add pkgForge's own root master config (1f35fa40)
- overlay .forge.toml master config on init manifest derivation (30937c69)
- add .forge.toml master config loader shared by all forges (1e07eec4)
- derive init manifest from project files instead of a hardcoded example (d0c721bf)

### Documentation

- document .forge.toml master config precedence in init (8351e32a)
- document .forge.toml master config precedence in init (e54f9f24)
- note init derives from project files (f7630609)
- document file-derived init with optional path (aa06f8cd)
- document file-derived init with optional path (08bcc16c)

### Maintenance

- cover master config precedence, fallbacks, and invalid TOML (75681c6e)
- sort conftest import per ruff isort rules (e1fb0a69)
- sort conftest import per ruff isort rules (33d902e6)
- sort conftest import per ruff isort rules (77dd8bed)
- cover init manifest derivation, defaults, and overwrite refusal (5795e4da)
- import example fixture from conftest (20e1c6b7)
- import example fixture from conftest (120f9239)
- import example fixture from conftest (02815701)
- add shared example manifest fixture for CLI-free tests (102b68c4)


## [1.2.0]

### Features

- compile owned Python bytecode in package staging (9635ec60)
- install pkgForge manual page (7a66a48d)
- add self-hosting Arch package manifest (fcbb0b84)
- define Arch ALPM transaction hooks (bbda836b)
- define Arch ALPM transaction hooks (8ea39f92)
- generate pacman ALPM transaction hooks (e89d1136)
- retain build recipe and source metadata with artifact (38c4c808)
- add Arch build-only payload mappings (e859d028)
- add Arch build-only payload mappings (3145bfa8)
- support build-only staged source mappings (ce33d1b1)
- expose native Arch package builds (6f1d817a)
- describe Arch lifecycle and package metadata (abc201be)
- describe Arch lifecycle and package metadata (618dd0d3)
- add native makepkg build and artifact inspection (f576b0c8)
- generate package lifecycle and metadata (299c3094)
- add buildable Debian example project (858d0c43)
- add buildable Debian example project (c5a65db9)
- expose Debian-family native package builds (77667389)
- support native Debian and Termux deb build profiles (9b225381)
- validate Termux deb metadata and packaged payload contents (848b8f2f)
- add complete Termux package example manifest (d0d4ba8d)
- add explicit Termux deb build command (04dff752)
- add profile-aware Debian toolchain diagnostics (6bfcdae6)
- build and inspect Termux deb packages (6ba59141)
- generate native Termux and Debian package manifests (2ee92235)
- define Debian and Termux package manifest fields (34aba4f1)
- expose native toolchain doctor command (037f2f5f)
- add native packaging toolchain diagnostics (b19511bc)
- discover third-party backends through Python entry points (f07fd728)
- support baseline refs in versioning metadata (449e44da)
- formalize target and versioning metadata schema (4dc50011)
- formalize target and versioning metadata schema (74211a0a)
- apply bundled JSON Schema and reject duplicate JSON keys (536c71ae)
- bundle v1 manifest schema with package (97e1e0e7)
- expose SemVer Forge version workflow in pkgForge CLI (a12fb2a7)
- add canonical JSON to SemVer Forge adapter (14574712)
- add RPM generator and update backend tests (43849f12)
- add RPM generator and update backend tests (230b6211)
- add RPM generator and update backend tests (3543bd44)
- add RPM generator and update backend tests (ba20bb3c)
- add versioned manifest schema and correct example files (32ae08f0)
- add versioned manifest schema and correct example files (b08f74e3)
- add versioned manifest schema and correct example files (c7462bcd)
- establish pkgForge packaging engine foundation (c816df86)

### Fixes

- quote pacman NoExtract adjustment safely (f05c03aa)
- allow manual pages in isolated pacman test root (23407086)
- verify the package-owned man page directly (261d4407)
- inspect package metadata with pacman -Qip (a8fa7ea6)
- keep Arch container changes out of checkout (1ce1853b)
- validate ALPM targets and pkgrel (581884e4)
- harden payload exclusions and build validation (102c2019)
- correct lifecycle newline and hook filename validation (28ce56e4)
- tighten package and lifecycle path validation (c7137103)
- exclude bytecode and generated build debris (4223c783)
- retain generated hook paths in build output (c40406d6)
- validate optional dependency descriptions (d497d544)
- create destination for root payload mapping (6395a966)
- preserve PKGBUILD path variable expansion (094c256e)
- report invalid payload source paths (463e13e8)
- handle malformed payload symlinks cleanly (b0b7cbab)
- repair multiline Debian build staging statements (17c4e6b7)
- correct Debian staging syntax (33f91f35)
- preserve legacy manifest compatibility (486de361)
- preserve legacy manifest compatibility (adad9898)
- harden Debian payload staging (8e87fd9c)
- validate Debian payload destination types (5fd5c9f7)
- parse labeled dpkg-deb metadata fields (d877489c)
- validate payload sources for both Debian profiles (506974b5)
- build conventional Debian packages with dpkg-deb (1be42727)
- enforce Debian version epoch and revision syntax (64999ffd)
- safely handle missing dpkg-deb stdout during inspection (942063c2)
- handle empty native tool output during validation (256feae1)
- reject empty Debian package destinations (76a4eecc)
- use real line breaks in mocked dpkg-deb output (b8c6c0e2)
- report Termux build capability and require package payload (435bad73)
- write valid temporary Termux package manifest JSON (54350aae)
- keep generated Termux manifest alive through native build (d06e0534)
- isolate repeatable Termux package build metadata (683696ea)
- emit valid control preview and newline checks (43fd11b2)
- write valid newline-separated Arch PKGBUILD (99eb2227)
- align SemVer Forge adapter config with companion CLI (469d9e44)
- configure mypy for jsonschema package without bundled stubs (97d6d13b)
- avoid loading executable plugins just to construct CLI help (88926865)
- resolve lint errors in versioning adapter and Debian backend (c7ba6fc7)
- resolve lint errors in versioning adapter and Debian backend (f7479ed3)
- represent Debian dependency mappings with uppercase metadata keys (abaf5b7d)
- represent Debian dependency mappings with uppercase metadata keys (973bf9bd)
- use uppercase-key mapping objects for Debian dependencies (d10ca67c)
- tighten blank-field semantic validation (bc9c96ef)
- rewrite Arch generator with clean syntax and validation (e205bde3)
- remove duplicate validation lines in Arch generator (d3a380ac)
- escape Debian substitution variables in generated control file (3fbb34cd)
- replace RPM generator with validated syntax and safer spec fields (49b3ea0f)
- repair RPM generator syntax errors (49732687)
- restore valid multiline Debian architecture condition (e751e9c4)
- repair Debian backend syntax after formatting (072de69d)
- correct escaped line breaks in Debian backend (2830a710)
- correct newline literals in CLI file generation (d97723c3)
- format CLI and type hints for strict checks (546dc8d2)
- align CLI, registry, tests, and example manifest (2a678f50)
- permit extensible target configuration sections (6ae50eec)
- add RPM target to canonical example manifest (a96c1fbd)
- add RPM target to canonical example manifest (2965ed49)
- add RPM target to canonical example manifest (231ea45c)
- format manifest validation and satisfy CI lint (de138921)
- create output directory before resolving generated paths (44869af9)
- register the initial generation backends (174046cf)
- use literal newline characters in CLI output (ddb912e1)
- avoid declaring an invalid placeholder license (e3ae407b)
- write literal newlines in generated metadata (7be7c581)

### Documentation

- reference project-specific standards in agent rules (f461efca)
- link project standards from README (f48cf4d9)
- record project standards documentation (936b7931)
- add project-specific documentation standards (22f4364a)
- add cross-platform packaging and user documentation rules (754a52cd)
- record successful native Arch lifecycle validation (72896c04)
- record successful native Arch lifecycle validation (abca6930)
- record successful native Arch lifecycle validation (dafefe31)
- record package-owned Python bytecode (4fc77efe)
- distinguish source caches from package-owned bytecode (e83a336f)
- clarify package-owned compiled bytecode (2e127f50)
- mention packaged pkgForge manual page (2fd9d191)
- record packaged command manual (ded02950)
- add pkgForge command manual page (05a678ac)
- distinguish mocked Arch validation from native host testing (d1dcf30b)
- record Arch engine implementation (ea41606a)
- update Arch backend architecture status (dd85069c)
- specify Arch metadata and lifecycle manifest fields (5e4f5f6b)
- document native Arch builds and package lifecycle (69cf6b60)
- define package lifecycle and filesystem ownership (510ecdf3)
- add executable Debian quick-start example (1e17438c)
- clarify Debian and Termux backend profiles (4b56962f)
- align packaging documentation with implementation (c904c90a)
- align packaging documentation with implementation (c786bb20)
- align packaging documentation with implementation (9cb3f62b)
- record real Debian build integration coverage (d0511dae)
- record native Debian integration coverage (2a8e0353)
- distinguish tested Debian build from pending Termux integration (397d1ca7)
- remove release settings from packaging examples (fc4d96f1)
- remove release settings from packaging examples (2f15c2b5)
- define pkgForge as an independent packaging engine (4ae5ba80)
- enforce independent packaging and versioning engines (0a5cd5a3)
- enforce independent packaging and versioning engines (2683d2a0)
- enforce independent packaging and versioning engines (7193d174)
- define package manifest without release-engine settings (7a559009)
- clarify standalone packaging engine scope (e0db0279)
- add pkgForge development guide (5c028625)
- define pkgForge versioning policy (f00c8933)
- establish pkgForge changelog (43c760fb)
- add repository agent instructions (f8e26882)
- clarify Debian-family build safety boundary (3154f3cf)
- distinguish generation from explicit native builds (2fe1c03e)
- correct Debian build support and validation details (feb29a91)
- update Debian backend build capabilities (387ae028)
- document both native Debian package profiles (f8180689)
- clarify shared Debian and Termux native build profiles (199de7dc)
- point Termux build instructions to runnable example (8628aaef)
- add payload for Termux package example (e4208f45)
- clarify Termux build and execution boundaries (351aaa8b)
- document Termux deb profile and native build workflow (e4181d13)
- document Termux deb profile and native build workflow (d154920c)
- document Termux deb profile and native build workflow (a4ea7ffb)
- sync public manifest schema for Debian and Termux (76b97509)
- document native toolchain diagnostics (1c962b27)
- describe schema validation and extensible backend plugins (d111c49a)
- describe schema validation and extensible backend plugins (46dee5d3)
- define third-party backend plugin contract (48cb47d4)
- clarify dependency mapping record format (57ca46e3)
- show canonical versioning settings in example manifest (9b429775)
- document SemVer integration and current backend limits (b6ab51af)
- document SemVer integration and current backend limits (d6a0bed7)
- document canonical JSON SemVer Forge integration (1e5ec36b)

### Maintenance

- updste dep list (fd65bf4f)
- initialize SemVer Forge project configuration (5f83fba9)
- diagnose manual page extraction path (12c20448)
- wrap bytecode ownership note (e28e8ab1)
- prepare minimal manual-page directory for package test (8f0e2045)
- verify pacman owns and removes generated bytecode (ad1ba06b)
- verify package-owned executable and manual page paths (a3c88fd9)
- expose installed package contents during verification (5c1dfa3d)
- include Arch source metadata in build artifact (954e7b6f)
- publish self-hosted package build artifact (5fdc4fab)
- verify installed pkgForge manual page (d35bcb6e)
- match pacman package info output (1bac41cf)
- build install and remove self-hosted package (b0d22a3a)
- wrap lifecycle timing diagnostic (8fb17cda)
- wrap Arch toolchain test lambda (8b0620b9)
- wrap payload validation diagnostics (0d11f6b6)
- format lifecycle generator for lint (9d7c14e1)
- update generator and toolchain expectations (9a585116)
- match valid shell array quoting (364e686d)
- validate pkgForge self-hosting Arch manifest (c2a22d74)
- align self-package manifest version (f43ba77e)
- bump pkgForge to 1.1.0 (408739e0)
- bump pkgForge to 1.1.0 (00e575d6)
- verify generated ALPM transaction hooks (bc0f7e41)
- cover PKGBUILD lifecycle and native build orchestration (ed957654)
- verify CLI and distribution artifacts (de042691)
- build checked-in Debian example in CI (f3d0667f)
- format maintainer file regression assertion (25f50d0f)
- align manifest compatibility coverage (6cd5e981)
- cover Debian payload staging edge cases (c53f0eb9)
- remove unused integration test import (9a2b7c0e)
- assert native Debian field labels (e403db18)
- wrap mocked Debian metadata output (2b78c49d)
- wrap mocked Debian metadata output (536b8a68)
- match native Debian metadata output format (629f20bc)
- model labeled dpkg-deb metadata output (620fa832)
- model actual dpkg-deb field output (b1208653)
- exercise real dpkg-deb package build in CI (40be01f0)
- wrap native build diagnostics (1b699557)
- wrap Debian backend validation message (4e7eadcd)
- reject release-engine settings in package manifest (6a2ee455)
- remove release settings from manifest validation (85933ed0)
- synchronize runtime version to 0.2.0 (faca12b9)
- bump pkgForge version to 0.2.0 (d1de484a)
- record pkgForge 0.2.0 changes (baf45642)
- remove SemVer adapter from standalone pkgForge (562fd167)
- remove SemVer adapter from standalone pkgForge (85d33733)
- remove SemVer adapter from standalone pkgForge (a5f2ab17)
- remove version-engine settings from package manifest (49e9ae0e)
- remove version-engine settings from package manifest (35d151d7)
- keep version lifecycle outside pkgForge (825edc98)
- cover conventional Debian native builds (84579bb7)
- cover conventional Debian prefix generation (a10618fd)
- cover Debian-family build API naming (22c3f1b4)
- verify Termux archive metadata and payload validation (290c6340)
- validate the shipped Termux example manifest (2179284e)
- import path helper for mocked Termux package builds (20a03592)
- cover Termux deb generation and native build orchestration (0d34bf83)
- cover native toolchain diagnostics (a16194c1)
- cover Arch PKGBUILD formatting and newline injection (95ff9eda)
- cover entry-point backend plugins and collision rejection (e71741d6)
- assert schema-level error for invalid versioning section type (dac4cfca)
- cover Debian dependency mapping records (683d3338)
- align example versioning keys with SemVer Forge adapter (4ba8ecdf)
- cover JSON Schema and duplicate-key validation (fb129800)
- verify SemVer config TOML and CLI flag forwarding (7f380e2f)
- format SemVer adapter for lint checks (752511ee)
- include runtime JSON Schema validation and package data (c37306c7)
- mark bundled schemas as package data (93a77ddc)
- cover SemVer Forge configuration adapter (b567645a)
- wrap long Arch backend expressions (94f0ae76)
- satisfy configured lint rules in backend generators (6e5e5d35)
- satisfy configured lint rules in backend generators (fded2a4b)
- format Debian generator and satisfy lint checks (f9ed8f53)
- satisfy configured Python lint rules (852e9985)
- satisfy configured Python lint rules (702a4eca)
- include packaging verification tools in development extras (8bc96d69)


All notable changes to pkgForge are documented here.

This changelog records changes to the pkgForge project itself. Versions of packages built by pkgForge are recorded in those projects' own changelogs.

## [Unreleased]

### Documentation
- Added project-specific standards for manifest authority, backend boundaries, package lifecycle safety, CLI/configuration references, and validation evidence.

## [1.1.0] - 2026-11-01

### Added
- Implement native Arch Linux package builds through makepkg, with pacman metadata and file-list inspection plus bsdtar archive validation.
- Generate pacman install scripts, ALPM transaction hooks, package handling notes, and .SRCINFO.
- Add Arch package metadata for optional dependencies, conflicts, provides, replacements, groups, backup configuration paths, source checksums, and build phases.
- Exclude common Python bytecode/cache, VCS, virtual-environment, and build-output debris from Arch payload staging.
- Add a self-hosting Arch package manifest that builds and installs the pkgForge Python wheel.
- Add and package a pkgForge section-1 manual page.
- Compile pkgForge bytecode inside Arch package staging so pacman tracks and removes the generated .pyc files.
- Document package lifecycle ownership, maintainer scripts, configuration preservation, triggers, man pages, and service integration.

### Fixed
- Keep package-owned file removal under native package-manager control; no generated uninstall hook deletes package files or user data.
- Require Arch builds to run as an unprivileged user and avoid dependency installation or package installation during builds.

### Validation
- Add mocked native-tool tests for Arch build orchestration, metadata inspection, payload exclusions, and lifecycle generation.
- Real Arch makepkg execution, package installation, and removal are verified in the Arch Linux CI container.

## [1.0.0] - 2026-11-01

### Changed
- Establish pkgForge as an independently usable packaging engine, with version lifecycle responsibilities kept outside the package manifest and CLI.
- Preserve optional legacy VERSIONING manifest metadata for schema v1 compatibility without invoking or depending on a version-management engine.

### Fixed
- Reject payload symlinks that resolve outside FILES_DIR while preserving safe in-root symlinks.
- Exclude the build output directory from directory payload copies and stage temporary build workspaces outside the payload tree.
- Apply FIX_PERMISSIONS during Debian payload staging, defaulting to normalized package permissions.
- Preserve supported Debian maintainer scripts and control files in the DEBIAN control directory.
- Reject symlinked Debian maintainer/control files.

### Added
- Add regression coverage for payload symlink escapes, recursive output inclusion, permission normalization, and maintainer-file preservation.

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
