"""Public packaging engine operations."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from .backends import get_backends
from .errors import GenerationError

NATIVE_TOOLCHAINS: dict[str, tuple[str, ...]] = {
    "debian": ("dpkg-deb", "dpkg-buildpackage"),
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
            "BUILD_SUPPORTED": False,
        }
        for backend in get_backends().values()
    ]


def check_toolchains(backend_name: str | None = None) -> dict[str, Any]:
    """Report native packaging executables available on PATH without executing them."""
    toolchains = NATIVE_TOOLCHAINS
    if backend_name is not None:
        if backend_name not in toolchains:
            raise GenerationError(
                f"no native toolchain is registered for {backend_name!r}; "
                f"supported backends: {', '.join(sorted(toolchains))}"
            )
        toolchains = {backend_name: toolchains[backend_name]}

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
