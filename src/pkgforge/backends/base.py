"""Backend contract and safe output helpers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from ..errors import GenerationError


class Backend(ABC):
    """A backend that writes packaging definitions but does not execute them."""

    name: str
    description: str
    supported_platforms: tuple[str, ...]
    generated_files: tuple[str, ...]

    @abstractmethod
    def generate(self, manifest: dict[str, Any], output_dir: Path) -> list[Path]:
        """Generate files below output_dir and return the written paths."""


def write_text(output_dir: Path, relative_path: str, content: str) -> Path:
    """Write one UTF-8 text file confined to output_dir, without overwriting."""
    output_dir.mkdir(parents=True, exist_ok=True)
    root = output_dir.resolve()
    relative = Path(relative_path)
    if relative.is_absolute() or ".." in relative.parts:
        raise GenerationError(f"unsafe generated relative path: {relative_path!r}")
    destination = root / relative
    if destination.exists() or destination.is_symlink():
        raise GenerationError(f"refusing to overwrite existing path: {destination}")
    current = root
    for part in relative.parts[:-1]:
        current = current / part
        if current.is_symlink():
            raise GenerationError(f"refusing to write through symlink: {current}")
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        resolved_parent = destination.parent.resolve()
        if resolved_parent != root and root not in resolved_parent.parents:
            raise GenerationError(f"generated path escaped output directory: {destination}")
        if destination.parent.is_symlink():
            raise GenerationError(f"refusing to write through symlink: {destination.parent}")
        with destination.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
    except GenerationError:
        raise
    except OSError as exc:
        raise GenerationError(f"cannot write {destination}: {exc}") from exc
    return destination
