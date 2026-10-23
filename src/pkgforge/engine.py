"""Public packaging engine operations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .backends import get_backends
from .errors import GenerationError


def list_backends() -> list[dict[str, Any]]:
    return [{"NAME": b.name, "DESCRIPTION": b.description, "SUPPORTED_PLATFORMS": list(b.supported_platforms), "GENERATED_FILES": list(b.generated_files), "BUILD_SUPPORTED": False} for b in get_backends().values()]


def generate(manifest: dict[str, Any], backend_name: str, output_dir: str | Path) -> list[Path]:
    """Generate backend text files. Never execute generated definitions."""
    backends = get_backends()
    if backend_name not in backends:
        raise GenerationError(f"unknown backend {backend_name!r}; available backends: {', '.join(sorted(backends))}")
    output = Path(output_dir)
    if output.exists() and not output.is_dir():
        raise GenerationError(f"output path exists and is not a directory: {output}")
    try:
        output.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise GenerationError(f"cannot create output directory {output}: {exc}") from exc
    target = manifest["TARGETS"].get(backend_name.upper())
    if target is None:
        raise GenerationError(f"manifest has no TARGETS.{backend_name.upper()} configuration; add it explicitly")
    if target.get("ENABLED", True) is not True:
        raise GenerationError(f"backend {backend_name!r} is disabled in the manifest")
    return backends[backend_name].generate(manifest, output)
