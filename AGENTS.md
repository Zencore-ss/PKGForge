# AGENTS.md

This file defines the operating rules for AI agents, coding assistants, automation, and human contributors working in pkgForge.

The governing principle is simple: make the smallest responsible change that fully satisfies the request, preserve existing work, update version metadata and documentation when implementation changes, and never claim unverified results.

## 1. Project identity

pkgForge is an independent cross-platform software packaging engine. It maintains one canonical JSON project manifest and delegates native package creation to the appropriate ecosystem tools.

Core goals:
- Maintain a versioned, validated canonical JSON manifest.
- Generate native packaging definitions through independent backends.
- Keep generation, native building, and artifact validation distinct.
- Preserve project source, configuration, history, and user work.
- Prefer reliable, testable implementation over scaffolding presented as finished functionality.

pkgForge is separate from version-management and release automation engines. A higher-level orchestrator may coordinate those engines, but pkgForge must remain independently usable.

## 2. Scope control and preservation

Before changing files:
1. Read this file and the relevant documentation.
2. Inspect the actual implementation, manifest/schema, tests, dependency metadata, version sources, and Git state relevant to the task.
3. Identify the smallest change that completes the request.
4. Record material uncertainties rather than guessing.

Do not perform unrelated refactors, renames, architecture changes, dependency replacements, formatting churn, or deletion. A rewrite requires explicit user authorization or evidence that a minimal repair is not reasonably possible. Explain the reason, affected files, preserved behavior, and migration/rollback considerations before a consequential rewrite.

Do not delete historical or potentially useful code casually. If archiving is appropriate and the repository has an archive convention, preserve provenance and update its index.

## 3. Canonical manifest contract

- `pkgforge.json` is the canonical project packaging manifest.
- It is UTF-8 JSON validated against a versioned JSON Schema and semantic rules.
- Canonical object keys use `UPPERCASE_SNAKE_CASE`; values use normal JSON types.
- Do not create a competing canonical manifest or silently duplicate authoritative metadata.
- The packaged project's version is `PROJECT.VERSION`.
- Native backend formats are generated outputs and may use the field naming required by their native tools.
- Do not infer operating-system package names from Python import names or distribution names. Require explicit mappings where needed.
- Do not add version-calculation, changelog, release, tagging, or version-sync configuration to the packaging manifest.

Read `docs/manifest.md` before changing manifest behavior or schema.

## 4. Backend and native-build boundaries

- Backend generation must not imply that a native package has been built.
- Native package tools remain responsible for native artifact creation.
- Do not install generated packages as a side effect of building.
- Do not execute generated shell recipes as a side effect of generation.
- Execute subprocesses with argument arrays, explicit working directories, bounded timeouts, captured diagnostics, and no shell unless a documented, justified exception exists.
- Validate payload paths and metadata before invoking native tools.
- Do not overwrite existing generated files or artifacts unless the user explicitly requests a separately designed replacement operation.
- Preserve the current default collision refusal behavior.

Read `docs/architecture.md`, `docs/manifest.md`, and the relevant backend implementation before modifying engine boundaries.

## 5. pkgForge engine version policy

Every meaningful implementation change must have its version impact assessed and recorded in the same change set.

For the pkgForge Python distribution:
- `pyproject.toml` is the build/release version source.
- `src/pkgforge/__init__.py` must remain synchronized.
- `CHANGELOG.md` records pkgForge engine changes.

Use `MAJOR.MINOR.PATCH`:
- PATCH: bug fixes and non-breaking maintenance.
- MINOR: backward-compatible features or new user-visible workflows.
- MAJOR: incompatible public API, CLI, manifest/schema, or behavior changes.

For implementation changes:
1. Inspect all version sources and release references.
2. Determine the appropriate SemVer impact.
3. Update `pyproject.toml` and `src/pkgforge/__init__.py` together.
4. Append one changelog entry for the new version.
5. Update relevant version documentation.
6. Verify version references agree and run available checks.

Audit-only work that does not modify implementation does not require a version bump. Do not create tags, publish releases, push artifacts, or perform remote release actions unless explicitly requested.

## 6. Changelog

For each implementation version bump, prepend one entry to `CHANGELOG.md`:

```markdown
## [x.y.z] - YYYY-MM-DD

### Added
- ...

### Changed
- ...

### Fixed
- ...

### Security
- ...

### Documentation
- ...
```

Include only applicable sections. Preserve all previous entries. Never duplicate a version heading. Use the actual work date, not a guessed date.

## 7. Documentation requirements

Keep documentation aligned with actual behavior. Update relevant files when changing:
- manifest fields or schema;
- backend generation or native build behavior;
- CLI commands and options;
- dependencies or supported Python versions;
- architecture, plugins, or safety boundaries.

Do not document planned behavior as implemented. Clearly label supported, experimental, planned, and unverified capabilities.

## 8. Testing and validation

Run the most relevant available checks. Typical project checks include:

```sh
pytest
ruff check .
mypy src
python -m build
python -m twine check dist/*
```

Only run commands whose dependencies are available and whose side effects are understood. Use targeted tests first, then broader checks where practical.

For native package backends, distinguish mocked tests from real native toolchain integration tests. Do not describe a mocked build as proof that a real ecosystem package was built successfully.

Never claim tests, builds, artifact inspection, CI, or release validation passed unless the result was observed. State unavailable checks plainly.

## 9. Security and execution safety

Treat manifests, paths, plugin entry points, and generated recipes as inputs requiring validation.

- Do not use `shell=True` casually.
- Do not execute arbitrary generated recipes during generation.
- Do not install packages or modify active system prefixes during build validation.
- Validate filesystem paths against their declared roots.
- Avoid logging secrets, credentials, or sensitive environment values.
- Treat third-party backend plugins as executable code and document that trust boundary.
- Keep destructive, publishing, tagging, and release actions outside ordinary packaging operations.

## 10. Git safety

Never reset user work, discard uncommitted changes, rewrite history, force-push, amend commits, delete branches, or delete files unless the user specifically requests that operation.

Do not suggest rebasing as a routine workflow. Keep commits focused and reviewable. Never claim a Git operation succeeded without observing its result.

## 11. Required completion report

Report:
- what changed;
- files changed;
- pkgForge version before and after when implementation changed;
- changelog/version documentation updates;
- tests and checks actually run, including results;
- checks not run and why;
- remaining limitations or unverified behavior.

Editing files alone is not proof of completion. Preserve failures and uncertainty in the report.

## 12. Task workflow

1. Read the request and repository rules.
2. Perform a read-only inspection of relevant code and files.
3. Identify scope, version impact, tests, and documentation.
4. Implement the smallest complete change.
5. Update tests and documentation.
6. Update version metadata and changelog for implementation changes.
7. Inspect the diff for unintended modifications.
8. Run relevant checks.
9. Report the exact evidence and remaining work.

Treat pkgForge as production software.


## Additional AI Agent Requirements: Packaging, Help, and User Documentation

Apply the Cross-Platform Packaging and User Documentation Contract below to this repository. For software products, this contract governs every supported distribution method. For templates and packaging-tool repositories, preserve the same requirements in generated project guidance and template output.



---

# Cross-Platform Packaging and User Documentation Contract

These requirements are additive. They supplement existing project-specific instructions and do not replace, weaken, or silently reinterpret them.

## 1. One product, one installation contract

Every supported distribution format for the same software MUST deliver an equivalent, complete product installation.

This requirement applies to every format the project supports, including as applicable:

- Python source distributions, wheels, and supported Python installers;
- Termux packages and Termux YAML manifests;
- Debian packages and APT repositories;
- Arch Linux packages and PKGBUILD-based builds;
- RPM packages;
- Alpine packages;
- AppImage and other portable Linux bundles;
- Windows installers and portable distributions;
- macOS application bundles, disk images, and installers;
- source builds and other project-supported installation paths.

A project is not required to support every format. The project MUST clearly identify which formats are supported, experimental, planned, or unsupported. However, once a format is declared supported, it MUST satisfy this contract.

The installation format is a delivery mechanism, not a separate product definition. Users MUST NOT receive materially different application capabilities, command interfaces, configuration behavior, or required resources merely because they selected a different package format.

## 2. Canonical release payload

Each product MUST define one canonical release payload or an equivalent machine-verifiable payload specification. Every supported packaging backend MUST derive its installed file set from that specification or from a demonstrably equivalent source of truth.

The specification MUST identify, as applicable:

- executable binaries and application entry points;
- Python modules, libraries, plugins, and runtime resources;
- GUI assets, icons, desktop entries, MIME definitions, and application metadata;
- default configuration files and configuration schema;
- templates, migrations, schemas, certificates, and other required data files;
- shell completion files and command aliases;
- man pages and other user manuals;
- usage examples and reference documentation;
- license, copyright, and third-party notices;
- changelog and release information;
- service definitions, integration files, and platform-specific support resources;
- uninstall metadata or other information required for safe removal.

Every packaging backend MUST install all files required for the software to function as documented. It MUST NOT omit a required resource merely because a packaging format or build script has a separate implementation.

Documentation may be installed in platform-appropriate locations, and platform-specific executable artifacts may differ. The logical documentation set and user-visible product capabilities MUST remain equivalent. A format-specific omission MUST be explicitly justified and documented.

## 3. Installation behavior parity

Every supported installer MUST implement the same product-level lifecycle contract:

- install the product and its required runtime resources;
- expose the documented commands, launchers, APIs, and interfaces;
- install or generate the same documented default configuration;
- preserve user configuration and user data during upgrades unless a documented migration explicitly requires otherwise;
- perform required configuration or data migrations safely and transparently;
- establish required permissions and platform integrations;
- report actionable errors when prerequisites or permissions are missing;
- support the documented upgrade and repair behavior;
- remove product-owned files during uninstall without deleting user data or unrelated files;
- provide an accurate installed-version and installation-location result where the platform supports it.

Package managers may own their native transaction, dependency, and uninstall mechanics. Product-specific scripts MUST NOT fight those mechanisms or perform surprising side effects.

Installing through a Python installer, Termux, APT/DEB, Arch, RPM, AppImage, Windows, macOS, or source installation MUST NOT result in different required application files, documentation, default behavior, command capabilities, or configuration semantics.

## 4. Platform-specific differences

Platform differences are allowed only when required by the operating system, runtime, package ecosystem, filesystem layout, security model, or user interaction conventions.

Examples include executable formats, filesystem destinations, service managers, desktop integration, permissions, signing, application bundle layout, dependency declarations, and platform-native launchers.

Every such difference MUST be:

1. identified in the packaging documentation;
2. limited to the platform-specific implementation detail;
3. tested or validated on the relevant platform when practical; and
4. prevented from changing the product-level contract without an explicit product decision.

Do not claim that two package formats are equivalent merely because both build successfully.

## 5. Packaging metadata, build scripts, and installers

All package metadata, manifests, build scripts, installer scripts, release workflows, and backend adapters MUST describe or produce the same canonical product payload.

Contributors and agents MUST inspect every supported packaging path when changing:

- application entry points or command names;
- modules, resources, plugins, assets, or runtime dependencies;
- default or user configuration;
- documentation or man pages;
- permissions, services, desktop integration, or filesystem paths;
- version metadata or release contents;
- installation, upgrade, repair, or uninstall behavior.

Do not independently add a file to one package format while omitting it from another supported format. Do not maintain conflicting versions of product metadata when a canonical source or generated manifest can be used.

Build scripts MUST distinguish building from installing. Building a package MUST NOT silently install it on the host, modify active system prefixes, publish a release, or perform unrelated destructive operations.

Generated metadata and package artifacts MUST be reproducible to the extent supported by the toolchain. Validation MUST distinguish metadata validation, mocked backend tests, native package builds, payload inspection, and actual installation tests. Passing one category MUST NOT be reported as proof of another.

## 6. Required packaging parity validation

For each supported format, maintain an auditable mapping between the canonical release payload and the package's installed filesystem contents.

Where practical, automate checks that compare:

- required paths and file presence;
- executable names and entry points;
- application version metadata;
- configuration defaults and schema;
- man pages and user documentation;
- icons, desktop entries, plugins, templates, and runtime data;
- dependency declarations and runtime requirements;
- uninstall ownership and preservation of user data.

A parity check MUST fail when a required payload item is missing from a supported package. Differences that are intentionally platform-specific MUST be enumerated as explicit exceptions rather than hidden through broad exclusions.

At least one clean installation test SHOULD be maintained for each supported package family and platform. Tests MUST verify actual installed behavior where feasible, not only inspect package metadata.

## 7. User manuals and man pages are required deliverables

Every user-facing software product MUST provide useful operating documentation appropriate to its interfaces. Documentation is part of the product, not an optional development extra.

For command-line applications, provide:

- a man page for the primary command;
- man pages for additional major commands when their interfaces warrant separate references;
- complete command and option reference documentation;
- examples of common and advanced workflows;
- help for applicable subcommands;
- installation, configuration, troubleshooting, and uninstall instructions.

For GUI applications, provide a user manual covering the interface, workflows, settings, dialogs, menus, shortcuts, supported file formats, error recovery, and relevant integration behavior.

For APIs, libraries, services, and automation tools, provide API or function references, configuration documentation, request/response or function examples, lifecycle information, and operational guidance appropriate to the actual public interface.

The manuals MUST be written for users and operators who did not develop the software. Use professional, neutral product documentation language. Do not address an individual maintainer, refer to private conversations, narrate how an AI agent wrote the code, or assume that the reader already knows the implementation.

Documentation MUST describe observed, implemented behavior. Clearly identify unsupported, experimental, optional, or platform-limited behavior.

## 8. Configuration documentation requirements

Every user-editable configuration file, environment variable, command-line setting, or remotely configurable option MUST be documented.

For each setting, document:

- exact key or option name;
- purpose and effect;
- data type;
- default value, or explicitly state that no default exists;
- accepted values, ranges, and format;
- whether the setting is required or optional;
- where the setting is read and how it is applied;
- precedence when multiple configuration sources exist;
- interactions or dependencies with other settings;
- validation rules and behavior for invalid values;
- a working example;
- whether a restart, reload, regeneration, or migration is required.

For structured configuration systems such as TOML, YAML, JSON, INI, or project-specific manifests, include a complete annotated example and explain every section and field. Do not document only the obvious settings while leaving nested or less common sections unexplained.

When configuration behavior is non-obvious, document the exact syntax and operational sequence. For example, a synchronization section must explain its supported targets, source and destination semantics, mapping rules, direction, conflict behavior, validation, and how a user can verify that synchronization occurred, but only to the extent those behaviors are confirmed by the implementation.

## 9. CLI and command help requirements

Every CLI MUST expose a discoverable general help interface, conventionally through `--help` and, where appropriate, `-h` or a `help` command.

Every command MUST communicate its purpose, syntax, arguments, options, defaults, accepted values, and relevant examples. Nested command systems MUST provide help for applicable subcommands, including a way to discover available subcommands without executing them.

Help output MUST:

- be accurate and generated from, or validated against, the actual command parser and implementation;
- include common usage examples;
- identify required and optional arguments;
- explain defaults and environment/configuration interactions;
- avoid exposing secrets or private implementation details;
- return useful output without performing the requested operation;
- use clear, user-facing language and actionable error messages.

If a command genuinely has no meaningful subcommands or no applicable secondary help surface, document why. Do not omit help merely for implementation convenience.

GUI applications and APIs MUST provide equivalent discoverability through their user manual, built-in help/about surfaces, API reference, or other appropriate interface documentation.

## 10. Documentation validation and release inclusion

Documentation must be checked as part of release validation.

For each supported package, verify that the applicable manuals, man pages, configuration references, examples, licenses, and notices are present in the installed payload and accessible at documented locations.

Man pages MUST use the correct section and platform installation conventions. Their source files MUST remain maintained alongside the implementation. Package build scripts MUST include them in the resulting artifact.

When a command, option, configuration key, API, UI action, installer, package format, or lifecycle behavior changes, update every affected user-facing reference in the same change set.

Do not leave examples, help output, or manuals describing removed or nonexistent behavior.

## 11. Contribution requirements for packaging changes

Any contribution that changes packaging, build metadata, release payloads, installers, installation paths, runtime dependencies, or uninstall behavior MUST:

1. inspect the canonical release payload specification;
2. inspect all supported package formats and their build/install scripts;
3. explain the intended behavior and any platform exceptions;
4. update all affected metadata and package definitions;
5. update user and maintainer documentation;
6. update or add payload parity and lifecycle tests where practical;
7. validate each affected package backend;
8. report which package formats were actually built and which were actually installed and tested.

A pull request MUST NOT be marked complete based solely on one successful package build when other supported formats may be affected.

## 12. AI agent enforcement

AI agents MUST treat this contract as a release requirement.

Before changing packaging, they MUST perform a read-only audit of all relevant package formats, metadata, build scripts, installer/uninstaller scripts, documentation payloads, and tests.

Agents MUST preserve existing files and behavior outside the explicit task scope. They MUST NOT delete, rewrite, reorganize, rename, or replace unrelated files or sections.

When a requested change cannot be applied consistently across supported formats, agents MUST identify the exact mismatch and either complete the consistent change or report the specific blocker. They MUST NOT silently update only the easiest backend.

Agents MUST NOT invent supported package formats, installation behavior, configuration semantics, commands, manual content, or validation results.

## Project-specific documentation standards

Before changing project behavior, packaging, interfaces, configuration, or release documentation, read [docs/PROJECT_STANDARDS.md](docs/PROJECT_STANDARDS.md) and keep it aligned with the actual implementation. These standards supplement this file and do not authorize unrelated changes.
