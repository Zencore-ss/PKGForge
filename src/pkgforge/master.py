"""Master configuration shared by all forges (.forge.toml)."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from .errors import PkgForgeError

MASTER_CONFIG_NAME = ".forge.toml"

PROJECT_FIELDS = ("NAME", "VERSION", "DESCRIPTION", "LICENSE", "MAINTAINER", "HOMEPAGE")


def load_master_config(root: str | Path) -> dict[str, Any] | None:
    """Read the master .forge.toml config under root, or None when absent."""
    path = Path(root) / MASTER_CONFIG_NAME
    if not path.is_file():
        return None
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise PkgForgeError(f"cannot read master config {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise PkgForgeError(f"master config root must be a TOML table: {path}")
    return data


def master_project(data: dict[str, Any]) -> dict[str, Any]:
    """Extract the shared [project] metadata as UPPERCASE_SNAKE_CASE fields."""
    project = data.get("project")
    if project is None:
        return {}
    if not isinstance(project, dict):
        raise PkgForgeError("master config [project] must be a TOML table")
    result: dict[str, Any] = {}
    for field in PROJECT_FIELDS:
        value = project.get(field.lower())
        if isinstance(value, str) and value.strip():
            result[field] = value
    return result
