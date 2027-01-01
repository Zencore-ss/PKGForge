"""Public packaging engine operations."""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

from .backends import get_backends
from .errors import GenerationError

NATIVE_TOOLCHAINS: dict[str, tuple[str, ...]] = {
    "debian": ("dpkg-deb",),
    "termux": ("termux-create-package", "dpkg-deb"),
    "arch": ("makepkg", "pacman", "bsdtar"),
    "rpm": ("rpmbuild",),
    "appimage": ("appimagetool",),
}


def list_backends() -> list[dict[str, Any]]:
    """Return backend capabilities without implying that scaffolds are buildable."""
    return [
        {
            "NAME": backend.name,
            "DESCRIPTION": backend.description,
            "SUPPORTED_PLATFORMS": list(backend.supported_platforms),
            "GENERATED_FILES": list(backend.generated_files),
            "BUILD_SUPPORTED": backend.name in {"debian", "arch"},
            "BUILD_PROFILES": (
                ["debian", "termux"]
                if backend.name == "debian"
                else ["arch"] if backend.name == "arch" else []
            ),
        }
        for backend in get_backends().values()
    ]


def check_toolchains(
    backend_name: str | None = None, profile: str | None = None
) -> dict[str, Any]:
    """Report native packaging executables available on PATH without executing them."""
    if profile is not None and (
        backend_name != "debian" or profile not in {"debian", "termux"}
    ):
        raise GenerationError(
            "the Debian backend supports only the 'debian' and 'termux' profiles"
        )

    if backend_name == "debian":
        selected_profile = profile or "debian"
        commands = NATIVE_TOOLCHAINS[selected_profile]
        key = "debian" if profile in {None, "debian"} else "debian:termux"
        toolchains = {key: commands}
    elif backend_name is not None:
        if backend_name not in NATIVE_TOOLCHAINS:
            raise GenerationError(
                f"no native toolchain is registered for {backend_name!r}; "
                f"supported backends: {', '.join(sorted(NATIVE_TOOLCHAINS))}"
            )
        toolchains = {backend_name: NATIVE_TOOLCHAINS[backend_name]}
    else:
        toolchains = {
            "debian": NATIVE_TOOLCHAINS["debian"],
            "termux": NATIVE_TOOLCHAINS["termux"],
            "arch": NATIVE_TOOLCHAINS["arch"],
            "rpm": NATIVE_TOOLCHAINS["rpm"],
            "appimage": NATIVE_TOOLCHAINS["appimage"],
        }

    results: dict[str, Any] = {}
    for name, commands in toolchains.items():
        detected = {command: shutil.which(command) for command in commands}
        results[name] = {
            "AVAILABLE": all(path is not None for path in detected.values()),
            "TOOLS": detected,
        }
    return {
        "AVAILABLE": all(item["AVAILABLE"] for item in results.values()),
        "BACKENDS": results,
    }


def generate(manifest: dict[str, Any], backend_name: str, output_dir: str | Path) -> list[Path]:
    """Generate backend text files. Never execute the generated definitions."""
    backends = get_backends()
    if backend_name not in backends:
        raise GenerationError(
            f"unknown backend {backend_name!r}; available backends: {', '.join(sorted(backends))}"
        )
    output = Path(output_dir)
    if output.exists() and not output.is_dir():
        raise GenerationError(f"output path exists and is not a directory: {output}")
    try:
        output.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise GenerationError(f"cannot create output directory {output}: {exc}") from exc
    target = manifest["TARGETS"].get(backend_name.upper())
    if target is None:
        raise GenerationError(
            f"manifest has no TARGETS.{backend_name.upper()} configuration; add it explicitly"
        )
    if target.get("ENABLED", True) is not True:
        raise GenerationError(f"backend {backend_name!r} is disabled in the manifest")
    return backends[backend_name].generate(manifest, output)


def _run(
    command: list[str],
    *,
    cwd: Path,
    timeout: int,
    operation: str,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env=env,
        )
    except subprocess.TimeoutExpired as exc:
        raise GenerationError(f"{operation} exceeded the {timeout}-second timeout") from exc
    except OSError as exc:
        raise GenerationError(f"could not start {operation}: {exc}") from exc
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "no diagnostic output"
        raise GenerationError(f"{operation} failed with exit code {result.returncode}: {detail}")
    return result


def _validate_deb(
    artifact: Path,
    *,
    output: Path,
    expected: tuple[str, str, str],
    destinations: list[str],
) -> None:
    executable = shutil.which("dpkg-deb")
    if executable is None:
        raise GenerationError(
            f"package was created at {artifact}, but dpkg-deb is unavailable for validation"
        )

    info = _run(
        [executable, "--info", str(artifact)],
        cwd=output,
        timeout=60,
        operation="dpkg-deb metadata inspection",
    )
    contents = _run(
        [executable, "--contents", str(artifact)],
        cwd=output,
        timeout=60,
        operation="dpkg-deb payload inspection",
    )
    fields = _run(
        [executable, "--field", str(artifact), "Package", "Version", "Architecture"],
        cwd=output,
        timeout=60,
        operation="dpkg-deb field inspection",
    )
    del info  # Successful --info is itself a required archive integrity check.

    parsed_fields: dict[str, str] = {}
    for line in fields.stdout.splitlines():
        field_name, separator, field_value = line.partition(":")
        if not separator:
            raise GenerationError(
                f"dpkg-deb returned an unrecognized metadata line: {line!r}"
            )
        parsed_fields[field_name.strip()] = field_value.strip()

    actual = (
        parsed_fields.get("Package"),
        parsed_fields.get("Version"),
        parsed_fields.get("Architecture"),
    )
    if actual != expected:
        raise GenerationError(
            f"package metadata does not match the manifest: expected {expected!r}, got {actual!r}"
        )

    listing = contents.stdout
    missing = [destination for destination in destinations if destination not in listing]
    if missing:
        raise GenerationError(
            "package archive is missing declared payload destinations: " + ", ".join(missing)
        )


def _copy_payload(
    files_root: Path,
    staging_root: Path,
    prefix: str,
    data_files: list[dict[str, Any]],
    *,
    excluded_path: Path | None = None,
) -> list[str]:
    installed: list[str] = []
    prefix_path = PurePosixPath(prefix.lstrip("/"))
    files_root = files_root.resolve()
    excluded = excluded_path.resolve() if excluded_path is not None else None

    for index, item in enumerate(data_files):
        source_value = item["SOURCE"]
        try:
            source = (files_root / source_value).resolve()
        except (OSError, RuntimeError) as exc:
            raise GenerationError(
                f"cannot resolve package payload source: {source_value!r}"
            ) from exc
        if files_root != source and files_root not in source.parents:
            raise GenerationError(
                f"DATA_FILES[{index}].SOURCE resolves outside FILES_DIR: {source_value!r}"
            )
        if not source.exists():
            raise GenerationError(f"package payload source does not exist: {source}")
        if not (source.is_file() or source.is_dir()):
            raise GenerationError(
                "package payload source is not a regular file or directory: "
                f"{source}"
            )

        # Preserve internal symlinks, but never package a link that escapes FILES_DIR.
        candidates = [source]
        if source.is_dir():
            candidates.extend(source.rglob("*"))
        for candidate in candidates:
            if candidate.is_symlink():
                try:
                    resolved = candidate.resolve()
                except (OSError, RuntimeError) as exc:
                    raise GenerationError(
                        f"cannot resolve payload symlink: {candidate}"
                    ) from exc
                if files_root != resolved and files_root not in resolved.parents:
                    raise GenerationError(
                        f"payload symlink escapes FILES_DIR: {candidate}"
                    )

        destination_value = item["DESTINATION"]
        destination = PurePosixPath(destination_value)
        if (
            destination.is_absolute()
            or not destination.parts
            or any(part in {"", ".", ".."} for part in destination.parts)
            or "\\" in destination_value
        ):
            raise GenerationError(
                f"DATA_FILES[{index}].DESTINATION must be a safe relative path"
            )
        relative = prefix_path / destination
        target = staging_root.joinpath(*relative.parts)
        target_resolved = target.resolve()
        if staging_root.resolve() not in target_resolved.parents:
            raise GenerationError(
                f"DATA_FILES[{index}].DESTINATION escapes the package staging directory"
            )
        if target.exists() or target.is_symlink():
            raise GenerationError(f"duplicate or overlapping package destination: {relative}")
        target.parent.mkdir(parents=True, exist_ok=True)

        # Intermediate directories are part of the package even with a private umask.
        for parent in target_resolved.parents:
            if parent == staging_root.resolve():
                break
            if not parent.is_symlink():
                parent.chmod(0o755)

        def ignore_excluded(directory: str, names: list[str]) -> set[str]:
            if excluded is None:
                return set()
            base = Path(directory)
            return {
                name for name in names
                if (base / name).resolve() == excluded
            }

        if source.is_dir():
            shutil.copytree(
                source,
                target,
                symlinks=True,
                ignore=ignore_excluded if excluded is not None else None,
            )
        else:
            shutil.copy2(source, target, follow_symlinks=False)

        if item.get("FIX_PERMISSIONS", True):
            copied = [target]
            if target.is_dir():
                copied.extend(target.rglob("*"))
            for path in copied:
                if path.is_symlink():
                    continue
                if path.is_dir():
                    path.chmod(0o755)
                else:
                    mode = path.stat().st_mode
                    path.chmod(0o755 if mode & 0o111 else 0o644)

        if item.get("EXECUTABLE"):
            target.chmod(0o755)
        installed.append(relative.as_posix())
    return installed


DEBIAN_CONTROL_FILES = (
    "conffiles", "config", "triggers", "postinst", "postrm",
    "preinst", "prerm", "templates", "shlibs", "symbols", "md5sums",
)


def _copy_debian_control_files(files_root: Path, control_dir: Path) -> None:
    """Preserve supported maintainer/control files supplied at FILES_DIR root."""
    for name in DEBIAN_CONTROL_FILES:
        source = files_root / name
        if not source.exists() and not source.is_symlink():
            continue
        if source.is_symlink() or not source.is_file():
            raise GenerationError(
                f"Debian control file must be a regular file, not a symlink or directory: {source}"
            )
        shutil.copy2(source, control_dir / name)


def _stage_wheels(
    target: dict[str, Any], root: Path, workspace: Path, timeout: int
) -> Path:
    """Install only pure wheels into a disposable package payload."""
    vendor = workspace / "deps"
    command = [
        sys.executable, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check",
        "install", "--no-input", "--only-binary=:all:", "--platform", "any",
        "--implementation", "py", "--abi", "none", "--no-compile", "--target", str(vendor),
    ]
    if target.get("PIP_NO_DEPS"):
        command.append("--no-deps")
    if target.get("WHEELHOUSE"):
        wheels = (root / target["WHEELHOUSE"]).resolve()
        if not wheels.is_dir():
            raise GenerationError(f"WHEELHOUSE is not a directory: {wheels}")
        command.extend(["--no-index", "--find-links", str(wheels)])
    command.extend(["--", *target["PIP_DEPENDENCIES"]])
    _run(command, cwd=workspace, timeout=timeout, operation="pip wheel staging")
    return vendor


def build_deb(
    manifest_path: str | Path,
    output_dir: str | Path,
    timeout: int = 1800,
    *,
    manifest_data: dict[str, Any] | None = None,
) -> Path:
    """Build a Debian or Termux .deb using that profile's native packaging tool."""
    from .manifest import load_manifest, validate_manifest_data

    manifest_file = Path(manifest_path).resolve()
    if not manifest_file.is_file():
        raise GenerationError(f"manifest does not exist: {manifest_file}")
    if timeout < 1:
        raise GenerationError("build timeout must be a positive number of seconds")

    manifest = (
        load_manifest(manifest_file) if manifest_data is None
        else validate_manifest_data(manifest_data, manifest_file)
    )
    target = manifest["TARGETS"].get("DEBIAN", {})
    profile = target.get("PROFILE", "debian")
    if profile not in {"debian", "termux"}:
        raise GenerationError("unsupported Debian package profile")

    output = Path(output_dir).resolve()
    if output.exists() and not output.is_dir():
        raise GenerationError(f"output path exists and is not a directory: {output}")
    output.mkdir(parents=True, exist_ok=True)

    files_root = Path(target.get("FILES_DIR", "."))
    if not files_root.is_absolute():
        files_root = manifest_file.parent / files_root
    files_root = files_root.resolve()
    if not files_root.is_dir():
        raise GenerationError(
            "package FILES_DIR does not exist or is not a directory: "
            f"{files_root}"
        )

    data_files = target.get("DATA_FILES", [])
    if not data_files:
        raise GenerationError(
            "Debian package builds require at least one TARGETS.DEBIAN.DATA_FILES entry"
        )
    for index, item in enumerate(data_files):
        source_value = item["SOURCE"]
        try:
            source = (files_root / source_value).resolve()
        except (OSError, RuntimeError) as exc:
            raise GenerationError(
                f"cannot resolve package payload source: {source_value!r}"
            ) from exc
        if files_root != source and files_root not in source.parents:
            raise GenerationError(
                f"DATA_FILES[{index}].SOURCE resolves outside FILES_DIR: {source_value!r}"
            )
        if not source.exists():
            raise GenerationError(f"package payload source does not exist: {source}")
        if source.is_dir() and (item.get("EXECUTABLE") or item.get("COMMAND_ALIASES")):
            raise GenerationError("EXECUTABLE and COMMAND_ALIASES require a file")
        if profile == "termux" and source.is_dir() and not item.get("RECURSIVE"):
            raise GenerationError(f"set RECURSIVE = true to include directory {source_value}")
        if not (source.is_file() or source.is_dir()):
            raise GenerationError(
                f"package payload source is not a regular file or directory: {source}"
            )

    package = target.get("PACKAGE_NAME")
    if package is None:
        package = re.sub(
            r"[^a-z0-9+.-]+", "-", manifest["PROJECT"]["NAME"].lower()
        ).strip("-+.")
    version = manifest["PROJECT"]["VERSION"]
    architecture = target.get("ARCHITECTURE", "all")
    artifact = output / f"{package}_{version}_{architecture}.deb"
    if artifact.exists():
        raise GenerationError(f"refusing to overwrite existing package: {artifact}")

    with tempfile.TemporaryDirectory(prefix=".pkgforge-build-") as workspace_name:
        workspace = Path(workspace_name)
        generated = generate(manifest, "debian", workspace)
        control_preview = next(path for path in generated if path.name == "control")
        config_path = next(
            path for path in generated if path.name == "termux-create-package.json"
        )
        prefix = target.get(
            "INSTALLATION_PREFIX",
            "/data/data/com.termux/files/usr" if profile == "termux" else "/usr",
        )

        extras: dict[str, Path] = {}
        if target.get("PYTHON_ENTRY_POINT"):
            command = manifest["BUILD"]["ENTRY_POINT"]
            extras[f"bin/{command}"] = workspace / "debian/launcher"
        if target.get("PIP_DEPENDENCIES"):
            extras[f"lib/{package}/deps"] = _stage_wheels(
                target, manifest_file.parent, workspace, timeout
            )

        if profile == "debian":
            executable = shutil.which("dpkg-deb")
            if executable is None:
                raise GenerationError("dpkg-deb was not found on PATH")
            staging = workspace / "package-root"
            staging.mkdir()
            staging.chmod(0o755)
            installed = _copy_payload(
                files_root, staging, prefix, data_files, excluded_path=output
            )
            for item in data_files:
                for name in item.get("COMMAND_ALIASES", []):
                    base = staging / prefix.lstrip("/")
                    link = base / "bin" / name
                    link.parent.mkdir(exist_ok=True)
                    link.parent.chmod(0o755)
                    link.symlink_to(os.path.relpath(base / item["DESTINATION"], link.parent))
                    installed.append(link.relative_to(staging).as_posix())
            for destination, extra in extras.items():
                installed.extend(_copy_payload(
                    extra.parent, staging, prefix,
                    [{"SOURCE": extra.name, "DESTINATION": destination}],
                ))
            control_dir = staging / "DEBIAN"
            control_dir.mkdir()
            control_dir.chmod(0o755)
            shutil.copy2(control_preview, control_dir / "control")
            (control_dir / "control").chmod(0o644)
            _copy_debian_control_files(files_root, control_dir)
            _run(
                [executable, "--build", "--root-owner-group", str(staging), str(artifact)],
                cwd=output,
                timeout=timeout,
                operation="dpkg-deb package build",
            )
            _validate_deb(
                artifact,
                output=output,
                expected=(package, version, architecture),
                destinations=installed,
            )
            return artifact

        config = json.loads(config_path.read_text(encoding="utf-8"))
        destinations = [item["DESTINATION"] for item in data_files]
        directories = [
            item for item in data_files if (files_root / item["SOURCE"]).is_dir()
        ]
        if directories:
            payload = workspace / "payload"
            _copy_payload(files_root, payload, "/", directories, excluded_path=output)
            for directory in directories:
                dest = PurePosixPath(directory["DESTINATION"]).as_posix()
                staged = payload / dest
                config["data_files"][dest]["source"] = str(staged)
                destinations.extend(
                    path.relative_to(payload).as_posix()
                    for path in staged.rglob("*") if path.is_file()
                )
        for destination, extra in extras.items():
            config["data_files"][destination] = {
                "source": str(extra), "source_recurse": extra.is_dir(), "fix_perm": True,
            }
            destinations.append(destination)
        config["files_dir"] = str(files_root)
        config["deb_dir"] = str(output)
        config["deb_name"] = artifact.name
        config_path.write_text(
            json.dumps(config, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        executable = shutil.which("termux-create-package")
        if executable is None:
            raise GenerationError(
                "termux-create-package was not found on PATH; install the official "
                "Termux package-building utility before running this command"
            )
        _run(
            [executable, str(config_path.resolve())],
            cwd=manifest_file.parent,
            timeout=timeout,
            operation="termux-create-package",
        )
        if not artifact.is_file():
            raise GenerationError(
                "termux-create-package reported success but expected artifact is "
                f"missing: {artifact}"
            )
        _validate_deb(
            artifact,
            output=output,
            expected=(package, version, architecture),
            destinations=destinations,
        )
        return artifact


ARCH_DEFAULT_EXCLUDES = {
    ".git", ".hg", ".svn", ".venv", "venv", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", ".tox", ".nox", ".cache", "build", "dist",
    ".coverage", ".DS_Store", "*.py[cod]", "*.egg-info", "*.log",
}


def _copy_arch_payload(
    files_root: Path,
    staging_root: Path,
    data_files: list[dict[str, Any]],
    output: Path,
    excludes: list[str],
) -> list[str]:
    """Stage declared Arch payload mappings, excluding common build debris."""
    files_root = files_root.resolve()
    staging_root.mkdir(parents=True, exist_ok=True)
    patterns = ARCH_DEFAULT_EXCLUDES | set(excludes)
    installed: list[str] = []
    destinations: set[str] = set()

    for index, item in enumerate(data_files):
        source_value = item["SOURCE"]
        relative_source = PurePosixPath(source_value)
        if source_value != "." and (
            relative_source.is_absolute()
            or any(part in {"..", ""} for part in relative_source.parts)
            or "\\" in source_value
            or "\n" in source_value
            or "\r" in source_value
        ):
            raise GenerationError(
                f"TARGETS.ARCH.DATA_FILES[{index}].SOURCE must be a safe relative path"
            )
        source = (
            files_root
            if source_value == "."
            else files_root.joinpath(*relative_source.parts)
        )
        if source.is_symlink():
            raise GenerationError(
                f"Arch payload source may not itself be a symlink: {source_value!r}"
            )
        try:
            resolved = source.resolve()
        except (OSError, RuntimeError) as exc:
            raise GenerationError(
                f"cannot resolve Arch payload source: {source_value!r}"
            ) from exc
        if files_root != resolved and files_root not in resolved.parents:
            raise GenerationError(
                f"Arch payload source resolves outside FILES_DIR: {source_value!r}"
            )
        if not source.exists() or not (source.is_file() or source.is_dir()):
            raise GenerationError(
                "Arch payload source does not exist or is not a file/directory: "
                f"{source}"
            )

        destination = item["DESTINATION"]
        dest_path = PurePosixPath(destination)
        if not destination or dest_path.is_absolute() or any(
            part in {"", ".", ".."} for part in dest_path.parts
        ) or "\\" in destination:
            raise GenerationError(
                f"TARGETS.ARCH.DATA_FILES[{index}].DESTINATION must be a safe relative path"
            )
        if any(
            destination == existing
            or destination.startswith(existing + "/")
            or existing.startswith(destination + "/")
            for existing in destinations
        ):
            raise GenerationError(f"overlapping Arch payload destination: {destination}")
        destinations.add(destination)

        candidates = [source]
        if source.is_dir():
            candidates.extend(source.rglob("*"))
        for candidate in candidates:
            try:
                candidate_relative = candidate.relative_to(files_root).as_posix()
            except ValueError:
                candidate_relative = candidate.name
            if (
                candidate.name in patterns
                or any(fnmatch.fnmatchcase(candidate_relative, pattern) for pattern in patterns)
                or candidate.resolve() == output
                or output in candidate.resolve().parents
            ):
                continue
            if candidate.is_symlink():
                try:
                    link_target = candidate.resolve(strict=True)
                except (OSError, RuntimeError) as exc:
                    raise GenerationError(f"broken Arch payload symlink: {candidate}") from exc
                if files_root != link_target and files_root not in link_target.parents:
                    raise GenerationError(f"Arch payload symlink escapes FILES_DIR: {candidate}")

        if source_value == ".":
            target = staging_root
            if any(staging_root.iterdir()):
                raise GenerationError("DATA_FILES source '.' must be the only Arch payload mapping")
        else:
            target = staging_root.joinpath(*relative_source.parts)
            if target.exists() or target.is_symlink():
                raise GenerationError(f"overlapping Arch payload source mappings: {source_value}")

        def ignored(directory: str, names: list[str]) -> set[str]:
            result: set[str] = set()
            for name in names:
                candidate = Path(directory) / name
                try:
                    relative = candidate.relative_to(files_root).as_posix()
                    resolved_candidate = candidate.resolve()
                except (OSError, RuntimeError, ValueError):
                    result.add(name)
                    continue
                if (
                    name in patterns
                    or any(fnmatch.fnmatchcase(relative, pattern) for pattern in patterns)
                    or resolved_candidate == output
                    or output in resolved_candidate.parents
                ):
                    result.add(name)
            return result

        if source.is_dir():
            if source_value == ".":
                shutil.copytree(source, target, dirs_exist_ok=True, symlinks=True, ignore=ignored)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(source, target, symlinks=True, ignore=ignored)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target, follow_symlinks=False)

        if item.get("FIX_PERMISSIONS", True):
            copied = [target]
            if target.is_dir():
                copied.extend(target.rglob("*"))
            for path in copied:
                if path.is_symlink():
                    continue
                if path.is_dir():
                    path.chmod(0o755)
                else:
                    mode = path.stat().st_mode
                    path.chmod(0o755 if mode & 0o111 else 0o644)
        installed.append(destination)

    return installed


def build_arch(
    manifest_path: str | Path,
    output_dir: str | Path,
    timeout: int = 1800,
) -> Path:
    """Build and inspect one Arch package with makepkg; never install it."""
    from .backends.arch import ArchBackend
    from .manifest import load_manifest

    manifest_file = Path(manifest_path).resolve()
    if not manifest_file.is_file():
        raise GenerationError(f"manifest does not exist: {manifest_file}")
    if timeout < 1:
        raise GenerationError("build timeout must be a positive number of seconds")
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        raise GenerationError("makepkg must not be run as root; use an unprivileged build user")

    manifest = load_manifest(manifest_file)
    target = manifest["TARGETS"].get("ARCH", {})
    if target.get("ENABLED", True) is not True:
        raise GenerationError("Arch backend is disabled in the manifest")
    makepkg = shutil.which("makepkg")
    pacman = shutil.which("pacman")
    bsdtar = shutil.which("bsdtar")
    missing = [
        name for name, executable in (
            ("makepkg", makepkg), ("pacman", pacman), ("bsdtar", bsdtar)
        ) if executable is None
    ]
    if missing:
        raise GenerationError("Arch build requires missing tool(s): " + ", ".join(missing))
    assert makepkg is not None and pacman is not None and bsdtar is not None

    output = Path(output_dir).resolve()
    if output.exists() and not output.is_dir():
        raise GenerationError(f"output path exists and is not a directory: {output}")
    output.mkdir(parents=True, exist_ok=True)

    pkgname = target.get("PACKAGE_NAME") or re.sub(
        r"[^a-z0-9@._+-]+", "-", manifest["PROJECT"]["NAME"].lower()
    ).strip("-")
    pkgver = manifest["PROJECT"]["VERSION"].replace("-", "_")
    pkgrel = str(target.get("RELEASE", "1"))
    files_root = Path(target.get("FILES_DIR", "."))
    if not files_root.is_absolute():
        files_root = manifest_file.parent / files_root
    files_root = files_root.resolve()
    data_files = target.get("DATA_FILES", [])
    if data_files and not files_root.is_dir():
        raise GenerationError(f"Arch FILES_DIR does not exist or is not a directory: {files_root}")

    with tempfile.TemporaryDirectory(prefix=".pkgforge-arch-") as workspace_name:
        workspace = Path(workspace_name)
        generated_files = ArchBackend().generate(manifest, workspace)
        generated_relative = [path.relative_to(workspace) for path in generated_files]
        generated_relative.append(Path(".SRCINFO"))
        existing_generated = [
            str(relative) for relative in generated_relative if (output / relative).exists()
        ]
        if existing_generated:
            raise GenerationError(
                "refusing to overwrite generated Arch packaging file(s): "
                + ", ".join(existing_generated)
            )
        if data_files:
            _copy_arch_payload(
                files_root, workspace / "payload", data_files, output, target.get("EXCLUDE", [])
            )

        environment = os.environ.copy()
        environment["LC_ALL"] = "C"
        srcinfo = _run(
            [makepkg, "--printsrcinfo"], cwd=workspace, timeout=min(timeout, 120),
            operation="makepkg .SRCINFO generation", env=environment,
        )
        (workspace / ".SRCINFO").write_text(srcinfo.stdout, encoding="utf-8")
        _run(
            [makepkg, "--noconfirm", "--cleanbuild", "--nodeps", "--log"],
            cwd=workspace, timeout=timeout, operation="makepkg Arch package build",
            env=environment,
        )

        artifacts = [
            path for path in workspace.glob("*.pkg.tar.*")
            if path.name.startswith(f"{pkgname}-") and not path.name.endswith(".sig")
        ]
        if len(artifacts) != 1:
            raise GenerationError(
                "makepkg must produce exactly one package artifact; "
                f"found {len(artifacts)} matching {pkgname!r}"
            )
        built = artifacts[0]
        metadata = _run(
            [pacman, "-Qip", str(built)],
            cwd=workspace,
            timeout=60,
            operation="pacman package metadata inspection",
            env=environment,
        )
        metadata_fields: dict[str, str] = {}
        for line in metadata.stdout.splitlines():
            field, separator, value = line.partition(":")
            if separator and field.strip() in {"Name", "Version", "Architecture"}:
                metadata_fields[field.strip()] = value.strip()
        actual = [
            metadata_fields.get("Name"),
            metadata_fields.get("Version"),
            metadata_fields.get("Architecture"),
        ]
        expected = [pkgname, f"{pkgver}-{pkgrel}", target.get("ARCHITECTURE", "any")]
        if actual != expected:
            raise GenerationError(
                f"Arch artifact metadata mismatch: expected {expected!r}, got {actual!r}"
            )

        listing = _run(
            [pacman, "-Qlp", str(built)], cwd=workspace, timeout=60,
            operation="pacman package file-list inspection", env=environment,
        )
        archive = _run(
            [bsdtar, "-tf", str(built)], cwd=workspace, timeout=60,
            operation="Arch package archive integrity inspection", env=environment,
        )
        if not archive.stdout.strip():
            raise GenerationError("Arch package archive contains no entries")
        listed_paths = {
            line.split(maxsplit=1)[-1].lstrip("./")
            for line in listing.stdout.splitlines() if line.strip()
        }
        missing = []
        for item in data_files:
            if item.get("STAGE_ONLY", False):
                continue
            destination = item["DESTINATION"].strip("/")
            if not any(
                path == destination or path.startswith(destination.rstrip("/") + "/")
                for path in listed_paths
            ):
                missing.append(destination)
        if missing:
            raise GenerationError(
                "Arch package is missing declared payload destinations: " + ", ".join(missing)
            )

        artifact = output / built.name
        if artifact.exists():
            raise GenerationError(f"refusing to overwrite existing package: {artifact}")
        shutil.copy2(built, artifact)
        for relative in generated_relative:
            destination = output / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(workspace / relative, destination)
        return artifact
