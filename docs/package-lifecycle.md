# Package lifecycle and filesystem ownership

pkgForge builds packages and their declared lifecycle metadata. It does not install or remove packages. The target package manager owns the transaction, file database, dependency resolution, upgrade behavior, and removal of package-owned files.

## Ownership rules

- Files included in an artifact are owned and tracked by the package manager.
- Do not write removal hooks that manually delete package-owned files. The package manager already removes them.
- Do not delete user data, application state, databases, credentials, or user-created files during uninstall unless a separate, explicit purge policy is designed and documented.
- Configuration files require package-manager-specific preservation metadata.
- Generated caches and build debris should be excluded while assembling the package, not cleaned up after uninstall.
- A lifecycle hook must be necessary, idempotent, bounded, noninteractive, and safe to run during an upgrade as well as a fresh install.

## Debian packages

The Debian builder preserves supported control files from the root of `TARGETS.DEBIAN.FILES_DIR`:

- `preinst`, `postinst`, `prerm`, and `postrm` maintainer scripts
- `conffiles` for package configuration-file ownership
- `triggers` for dpkg trigger declarations
- `config`, `templates`, `shlibs`, `symbols`, and `md5sums`

These files are copied into the package's `DEBIAN/` directory. They must be regular files, not symlinks. Maintainer scripts are package-provided shell code and may run with elevated privileges during package transactions. Review them before installation.

For configuration files, declare the appropriate paths in `conffiles`. Do not use `postrm` to erase user-modified configuration. Debian's remove and purge operations have different configuration-file semantics; package scripts must respect that distinction.

## Arch Linux packages

The Arch backend generates:

- `PKGBUILD` for makepkg
- `<pkgname>.install` when one or more pacman lifecycle functions are configured
- `hooks/*.hook` for configured ALPM transaction hooks
- `PACKAGE-NOTES.md` describing package operations and configured lifecycle behavior
- `.SRCINFO` during a native build, using `makepkg --printsrcinfo`

### Pacman install scripts

Configure `TARGETS.ARCH.INSTALL_HOOKS` with any of:

- `PRE_INSTALL`
- `POST_INSTALL`
- `PRE_UPGRADE`
- `POST_UPGRADE`
- `PRE_REMOVE`
- `POST_REMOVE`

Each value is an array of shell commands. The generated functions run as root during pacman transactions. They must be reviewed, idempotent, and safe for both upgrade and removal paths. No install script is generated when the setting is empty.

### ALPM transaction hooks

Configure `TARGETS.ARCH.ALPM_HOOKS` to generate hooks installed under `/usr/share/libalpm/hooks/`. A hook declares its transaction timing, operations, type, target patterns, and absolute executable path. Use these for genuine transaction-triggered maintenance such as refreshing a system cache after relevant files change. Do not use them as a substitute for package file ownership.

### Configuration files

List configuration paths relative to the filesystem root in `TARGETS.ARCH.BACKUP`, for example `etc/pkgforge/config.toml`. Pacman uses this metadata to preserve modified configuration across upgrades and to handle backup files during removal. Do not add application state or user data to this list merely to keep it around.

## Caches, bytecode, and generated files

Arch payload staging excludes common development debris by default, including:

- `__pycache__/`, `*.pyc`, `*.pyo`, and `*.pyd`
- `.git/`, `.hg/`, and `.svn/`
- `.venv/`, `venv/`, and common test/type/lint caches
- `build/`, `dist/`, and `*.egg-info/`

Additional patterns can be listed in `TARGETS.ARCH.EXCLUDE`. These are source-staging exclusions. If a Python package should ship precompiled bytecode, compile it inside the package staging root during the PKGBUILD package() function; the resulting .pyc files then belong to the package and pacman removes them with the package. pkgForge does not generate uninstall-time cache deletion for arbitrary runtime caches because those files are not necessarily package-owned.

For Debian and Termux, keep generated caches out of the declared `DATA_FILES` payload. A future shared exclusion policy can be added without changing the native package-manager ownership model.

## Man pages, services, and other system integration

Man pages, desktop files, systemd unit files, tmpfiles configuration, sysusers configuration, shell completions, icons, and application data are ordinary package payload files. Declare their source and destination mappings in the backend target. For example, a section-1 man page belongs under `usr/share/man/man1/`.

Service units should be shipped as files. Enabling or starting a service is a separate system policy and must not happen implicitly. If a transaction requires a daemon reload, use a narrowly scoped, reviewed lifecycle hook or ALPM hook. Do not assume every package should start its service immediately after installation.

## Build-time execution and trust

Generating a recipe does not execute it. A native build does execute the PKGBUILD's prepare/build/check/package functions through makepkg. Commands in `BUILD_COMMANDS`, `CHECK_COMMANDS`, `PACKAGE_COMMANDS`, lifecycle hooks, and ALPM hooks are executable code. Only build manifests and hooks from trusted sources.

The Arch builder runs makepkg as an unprivileged user, does not use `--syncdeps`, does not install dependencies, does not invoke pacman installation, and inspects the resulting package before copying it to the requested output directory.

## Current support boundary

- Debian: native .deb build and archive inspection; supported maintainer/control files are preserved.
- Termux: native build orchestration exists; a real Termux-device build remains to be verified.
- Arch: native makepkg build, package metadata/file-list inspection, generated pacman install scripts, ALPM hooks, and .SRCINFO generation.
- RPM and AppImage: generators only; native lifecycle/build support is not yet implemented.

SemVer Forge remains a separate version-management engine. ProForge can coordinate version synchronization and package construction without coupling either engine to the other.

## Installing pkgForge itself on Termux

The Termux package targets Python 3.14. APT provides Python, pip and the native
`rpds-py` extension. The configure hook installs the remaining runtime dependencies
into `$PREFIX/lib/pkgforge/deps`. Only the pkgforge launcher adds this directory to
its Python path. Removing the package removes this private dependency directory.
A failed wheel download leaves the previous dependencies intact. Restore access
to the Python index and run `dpkg --configure pkgforge` to retry.

When changing Python requirements, refresh the pure Python wheel versions and
SHA-256 hashes in `packaging/termux/requirements.txt`, including transitive
dependencies for Python 3.14. The installer uses `--no-deps` because APT owns
the native extension. Verify initialization and validation without global pip packages.
