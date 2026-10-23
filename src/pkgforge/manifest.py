"""Load and validate canonical pkgForge JSON manifests."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .errors import ManifestError

KEY_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")
SUPPORTED_SCHEMA_VERSION = 1
REQUIRED_TOP_LEVEL = {
    "SCHEMA_VERSION",
    "PROJECT",
    "BUILD",
    "DEPENDENCIES",
    "TARGETS",
    "PACKAGING",
}


def _fail(message: str, path: Path | None = None) -> ManifestError:
    prefix = f"{path}: " if path is not None else ""
    return ManifestError(prefix + message)


def _validate_key_case(value: Any, location: str = "$") -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if not isinstance(key, str) or not KEY_PATTERN.fullmatch(key):
                raise _fail(
                    f"key {key!r} at {location} must use UPPERCASE_SNAKE_CASE "
                    "(A-Z, 0-9, and underscores)"
                )
            _validate_key_case(nested, f"{location}.{key}")
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            _validate_key_case(nested, f"{location}[{index}]")


def validate_manifest_data(data: Any, source: Path | None = None) -> dict[str, Any]:
    """Validate structural and semantic rules and return the manifest mapping."""
    if not isinstance(data, dict):
        raise _fail("manifest root must be a JSON object", source)

    _validate_key_case(data)
    missing = sorted(REQUIRED_TOP_LEVEL - data.keys())
    if missing:
        raise _fail("missing required top-level section(s): " + ", ".join(missing), source)

    allowed = REQUIRED_TOP_LEVEL | {"VERSIONING", "METADATA"}
    extra = sorted(data.keys() - allowed)
    if extra:
        raise _fail("unknown top-level section(s): " + ", ".join(extra), source)

    schema_version = data["SCHEMA_VERSION"]
    if type(schema_version) is not int:
        raise _fail("SCHEMA_VERSION must be an integer", source)
    if schema_version != SUPPORTED_SCHEMA_VERSION:
        raise _fail(
            f"unsupported SCHEMA_VERSION {schema_version}; "
            f"supported version is {SUPPORTED_SCHEMA_VERSION}",
            source,
        )

    for section in ("PROJECT", "BUILD", "DEPENDENCIES", "TARGETS", "PACKAGING"):
        if not isinstance(data[section], dict):
            raise _fail(f"{section} must be a JSON object", source)

    project = data["PROJECT"]
    for field in ("NAME", "VERSION", "DESCRIPTION", "LICENSE"):
        if not isinstance(project.get(field), str) or not project[field].strip():
            raise _fail(f"PROJECT.{field} must be a non-empty string", source)

    build = data["BUILD"]
    for field in ("LANGUAGE", "SYSTEM"):
        value = build.get(field)
        if not isinstance(value, str) or not value.strip():
            raise _fail(f"BUILD.{field} must be a non-empty string", source)

    dependencies = data["DEPENDENCIES"]
    for group in ("BUILD", "RUNTIME", "OPTIONAL"):
        if group not in dependencies:
            continue
        values = dependencies[group]
        if not isinstance(values, list) or not all(
            isinstance(item, str) and item.strip() for item in values
        ):
            raise _fail(
                f"DEPENDENCIES.{group} must be an array of non-empty strings",
                source,
            )

    targets = data["TARGETS"]
    if not targets:
        raise _fail("TARGETS must contain at least one target", source)
    for name, target in targets.items():
        if not isinstance(target, dict):
            raise _fail(f"TARGETS.{name} must be a JSON object", source)
        if "ENABLED" in target and type(target["ENABLED"]) is not bool:
            raise _fail(f"TARGETS.{name}.ENABLED must be a boolean", source)

    packaging = data["PACKAGING"]
    output_directory = packaging.get("OUTPUT_DIRECTORY")
    if output_directory is not None and (
        not isinstance(output_directory, str) or not output_directory.strip()
    ):
        raise _fail("PACKAGING.OUTPUT_DIRECTORY must be a non-empty string", source)
    for field in ("GENERATE_ONLY", "VALIDATE_ARTIFACTS"):
        if field in packaging and type(packaging[field]) is not bool:
            raise _fail(f"PACKAGING.{field} must be a boolean", source)

    return data


def load_manifest(path: str | Path) -> dict[str, Any]:
    """Read a UTF-8 JSON manifest and validate it."""
    manifest_path = Path(path)
    try:
        raw = manifest_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise _fail(f"cannot read manifest: {exc}", manifest_path) from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise _fail(
            f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}",
            manifest_path,
        ) from exc

    return validate_manifest_data(data, manifest_path)
