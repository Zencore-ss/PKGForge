# pkgForge Project Standards

These standards describe pkgForge as a packaging engine. They supplement `AGENTS.md`, the manifest documentation, and the existing package lifecycle documentation.

## Product boundary

pkgForge is an independent packaging engine. It consumes the canonical project manifest and produces or coordinates packaging metadata for native ecosystems. Keep these stages distinct:

1. manifest discovery and validation;
2. backend metadata or recipe generation;
3. native package building by the ecosystem's own toolchain;
4. artifact inspection and validation;
5. installation and runtime verification.

Never describe a generated recipe as a built package, or a successful package build as proof that installation works.

## Canonical manifest

- Treat `pkgforge.json` and its versioned schema as the authority for pkgForge project metadata.
- Document every supported field, type, default, constraint, and interaction.
- Mark proposed, experimental, and unsupported fields clearly.
- Do not invent implicit mappings from language package names to operating-system package names.
- Keep release/version automation separate from package-manifest responsibilities unless the project explicitly changes that boundary.

## Backend consistency

Each backend must express the same project intent using native ecosystem syntax. Native field names, dependency syntax, directory layout, and tool requirements may differ. Those differences must not silently change the declared payload or project metadata.

Document supported backends individually, including prerequisites, generation output, native build command, validation command, and known limitations. Do not claim a backend is supported solely because a template or placeholder exists.

## Safety and lifecycle

- Generation must not execute generated recipes or install packages.
- Building must not silently install, publish, tag, or overwrite existing artifacts.
- Preserve user data and configuration during upgrade and removal.
- Explain ownership boundaries for files created by packages versus user data.
- Treat manifest paths, plugin code, and generated recipes as untrusted inputs.
- Document destructive operations and require explicit user intent.

## CLI and configuration documentation

Document every command, subcommand, option, exit status, configuration key, environment variable, default, and example against the actual implementation. Keep `--help`, man pages, README usage, and reference docs consistent. Document the exact schema and validation behavior; do not infer behavior from field names.

## Validation and release evidence

Report manifest validation, backend generation tests, native package builds, artifact inspection, and actual install tests as separate results. Record which backends were exercised and which were not. A mocked backend test is not a native package build.

## Documentation-only changes

Documentation-only changes do not require an engine version bump unless the repository's versioning rules explicitly say otherwise. Record documentation additions in the changelog without implying code or backend behavior changed.
