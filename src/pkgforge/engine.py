"""Public packaging engine operations."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .backends import get_backends
from .errors import GenerationError

NATIVE_TOOLCHAINS: dict[str, tuple[str, ...]] = {
    "debian": ("dpkg-deb",),
    "arch": ("makepkg",),
    "rpm": ("rpmbuild",),
    "appimage": ("appimagetool",),
}


def list_backends() -> list[dict[str, Any]]:
    return [
        {
            "NAME": backend.name,
            "DESCRIPTION": backend.description,
            "SUPPORTED_PLATFORMS": list(backend.supported_platforms),
            "GENERATED_FILES": list(backend.generated_files),
            "BUILD_SUPPORTED": backend.name == "debian",
            "BUILD_PROFILES": ["termux"] if backend.name == "debian" else [],
        }
        for backend in get_backends().values()
    ]


def check_toolchains(
    backend_name: str | None = None, profile: str | None = None
) -> dict[str, Any]:
    """Report native packaging executables available on PATH without executing them."""
    toolchains = NATIVE_TOOLCHAINS
    if profile is not None and (backend_name != "debian" or profile != "termux"):
        raise GenerationError("only the Debian backend supports the 'termux' doctor profile")
    if backend_name is not None:
        if backend_name not in toolchains:
            raise GenerationError(
                f"no native toolchain is registered for {backend_name!r}; "
                f"supported backends: {', '.join(sorted(toolchains))}"
            )
        commands = (
            ("termux-create-package", "dpkg-deb")
            if profile == "termux"
            else toolchains[backend_name]
        )
        key = f"{backend_name}:{profile}" if profile else backend_name
        toolchains = {key: commands}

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



def build_termux_deb(
    manifest_path: str | Path,
    output_dir: str | Path,
    timeout: int = 1800,
) -> Path:
    """Build and inspect a Termux .deb using termux-create-package and dpkg-deb."""
    from .manifest import load_manifest

    manifest_file = Path(manifest_path).resolve()
    if not manifest_file.is_file():
        raise GenerationError(f"manifest does not exist: {manifest_file}")
    if timeout < 1:
        raise GenerationError("build timeout must be a positive number of seconds")

    manifest = load_manifest(manifest_file)
    target = manifest["TARGETS"].get("DEBIAN", {})
    if target.get("PROFILE", "debian") != "termux":
        raise GenerationError(
            "this build command currently supports TARGETS.DEBIAN.PROFILE='termux' only"
        )

    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)

    files_dir_value = target.get("FILES_DIR", ".")
    files_root = Path(files_dir_value)
    if not files_root.is_absolute():
        files_root = manifest_file.parent / files_root
    files_root = files_root.resolve()
    if not files_root.is_dir():
        raise GenerationError(f"package FILES_DIR does not exist or is not a directory: {files_root}")

    data_files = target.get("DATA_FILES", [])
    if not data_files:
        raise GenerationError(
            "Termux package builds require at least one TARGETS.DEBIAN.DATA_FILES entry"
        )
    for index, item in enumerate(data_files):
        source = (files_root / item["SOURCE"]).resolve()
        if files_root != source and files_root not in source.parents:
            raise GenerationError(
                f"DATA_FILES[{index}].SOURCE resolves outside FILES_DIR: {item['SOURCE']!r}"
            )
        if not source.exists():
            raise GenerationError(f"package payload source does not exist: {source}")

    package = target.get("PACKAGE_NAME")
    if package is None:
        import re

        package = re.sub(
            r"[^a-z0-9+.-]+", "-", manifest["PROJECT"]["NAME"].lower()
        ).strip("-+.")
    version = manifest["PROJECT"]["VERSION"]
    architecture = target.get("ARCHITECTURE", "all")
    artifact = output / f"{package}_{version}_{architecture}.deb"
    if artifact.exists():
        raise GenerationError(f"refusing to overwrite existing package: {artifact}")

    with tempfile.TemporaryDirectory(prefix=".pkgforge-build-", dir=output) as workspace:
        generated = generate(manifest, "debian", Path(workspace))
        config_path = next(
            path for path in generated if path.name == "termux-create-package.json"
        )
        config = json.loads(config_path.read_text(encoding="utf-8"))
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
        try:
            result = subprocess.run(
                [executable, str(config_path.resolve())],
                cwd=manifest_file.parent,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise GenerationError(
                f"Termux package build exceeded the {timeout}-second timeout"
            ) from exc
        except OSError as exc:
            raise GenerationError(f"could not start termux-create-package: {exc}") from exc

        if result.stdout:
            print(result.stdout, end="")
        if result.returncode != 0:
            detail = result.stderr.strip() or result.stdout.strip() or "no diagnostic output"
            raise GenerationError(
                f"termux-create-package failed with exit code {result.returncode}: {detail}"
            )
        if not artifact.is_file():
            raise GenerationError(
                f"termux-create-package reported success but expected artifact is missing: {artifact}"
            )

        dpkg_deb = shutil.which("dpkg-deb")
        if dpkg_deb is None:
            raise GenerationError(
                f"package was created at {artifact}, but dpkg-deb is unavailable for validation"
            )
        validation_commands = (
            ["--info", str(artifact)],
            ["--contents", str(artifact)],
            ["--field", str(artifact), "Package", "Version", "Architecture"],
        )
        validation_results: list[subprocess.CompletedProcess[str]] = []
        for arguments in validation_commands:
            try:
                validation = subprocess.run(
                    [dpkg_deb, *arguments],
                    cwd=output,
                    capture_output=True,
                    text=True,
                    timeout=60,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise GenerationError(
                    f"package was created at {artifact}, but dpkg-deb validation "
                    f"could not run: {exc}"
                ) from exc
            if validation.returncode != 0:
                detail = (validation.stderr or "").strip() or (validation.stdout or "").strip()
                raise GenerationError(
                    f"package was created but dpkg-deb rejected it: {detail}"
                )
            validation_results.append(validation)

        expected_fields = [package, version, architecture]
        actual_fields = validation_results[2].stdout.splitlines()
        if actual_fields != expected_fields:
            raise GenerationError(
                "package metadata does not match the manifest: "
                f"expected {expected_fields!r}, got {actual_fields!r}"
            )
        contents = validation_results[1].stdout
        missing_payload = [
            item["DESTINATION"]
            for item in data_files
            if item["DESTINATION"] not in contents
        ]
        if missing_payload:
            raise GenerationError(
                "package archive is missing declared payload destinations: "
                + ", ".join(missing_payload)
            )
        return artifact
