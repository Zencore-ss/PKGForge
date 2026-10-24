"""Load and validate canonical pkgForge JSON manifests."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker, SchemaError

from .errors import ManifestError

KEY_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")
SEMVER_PATTERN = re.compile(r"^(0|[1-9][0-9]*)[.](0|[1-9][0-9]*)[.](0|[1-9][0-9]*)(-[0-9A-Za-z-]+([.][0-9A-Za-z-]+)*)?([+][0-9A-Za-z-]+([.][0-9A-Za-z-]+)*)?$")  # noqa: E501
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


def _object_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate JSON object names rather than silently keeping the last value."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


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


@lru_cache(maxsize=1)
def _schema_validator() -> Any:
    """Load the packaged schema once; runtime validation does not fetch network resources."""
    try:
        schema_text = (
            files("pkgforge.schemas")
            .joinpath("pkgforge-v1.schema.json")
            .read_text(encoding="utf-8")
        )
        schema = json.loads(schema_text)
        Draft202012Validator.check_schema(schema)
        return Draft202012Validator(schema, format_checker=FormatChecker())
    except (OSError, json.JSONDecodeError, SchemaError) as exc:
        raise ManifestError(f"bundled manifest schema could not be loaded: {exc}") from exc


def _schema_location(error: Any) -> str:
    location = "$"
    for part in error.absolute_path:
        location += f"[{part}]" if isinstance(part, int) else f".{part}"
    return location


def validate_manifest_data(data: Any, source: Path | None = None) -> dict[str, Any]:
    """Validate the versioned JSON Schema and pkgForge semantic rules."""
    if not isinstance(data, dict):
        raise _fail("manifest root must be a JSON object", source)

    _validate_key_case(data)

    schema_errors = sorted(
        _schema_validator().iter_errors(data),
        key=lambda error: (
            tuple(str(part) for part in error.absolute_path),
            error.message,
        ),
    )
    if schema_errors:
        error = schema_errors[0]
        raise _fail(
            f"schema violation at {_schema_location(error)}: {error.message}",
            source,
        )

    schema_version = data["SCHEMA_VERSION"]
    if type(schema_version) is not int:
        raise _fail("SCHEMA_VERSION must be an integer", source)
    if schema_version != SUPPORTED_SCHEMA_VERSION:
        raise _fail(
            f"unsupported SCHEMA_VERSION {schema_version}; "
            f"supported version is {SUPPORTED_SCHEMA_VERSION}",
            source,
        )

    project = data["PROJECT"]
    for field in ("NAME", "VERSION", "DESCRIPTION", "LICENSE"):
        if not project[field].strip():
            raise _fail(f"PROJECT.{field} must not be blank", source)
    if not SEMVER_PATTERN.fullmatch(project["VERSION"]):
        raise _fail("PROJECT.VERSION must be valid SemVer (MAJOR.MINOR.PATCH with optional prerelease/build metadata)", source)  # noqa: E501

    build = data["BUILD"]
    for field in ("LANGUAGE", "SYSTEM"):
        if not build[field].strip():
            raise _fail(f"BUILD.{field} must not be blank", source)

    dependencies = data["DEPENDENCIES"]
    for group in ("BUILD", "RUNTIME", "OPTIONAL"):
        if group in dependencies and not all(
            isinstance(item, str) and item.strip() for item in dependencies[group]
        ):
            raise _fail(
                f"DEPENDENCIES.{group} must contain only non-empty strings",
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

    if "VERSIONING" in data:
        versioning = data["VERSIONING"]
        if not isinstance(versioning, dict):
            raise _fail("VERSIONING must be a JSON object", source)
        sync_targets = versioning.get("SYNC_TARGETS", [])
        if not isinstance(sync_targets, list):
            raise _fail("VERSIONING.SYNC_TARGETS must be an array", source)
        seen_files: set[str] = set()
        for index, target in enumerate(sync_targets):
            location = f"VERSIONING.SYNC_TARGETS[{index}]"
            if not isinstance(target, dict) or set(target) - {"TYPE", "FILE", "KEY"}:
                raise _fail(f"{location} must contain only TYPE, FILE, and optional KEY", source)  # noqa: E501
            target_type, target_file, target_key = target.get("TYPE"), target.get("FILE"), target.get("KEY")  # noqa: E501
            if target_type not in {"text", "json", "shell", "debian"}:
                raise _fail(f"{location}.TYPE must be text, json, shell, or debian", source)
            if not isinstance(target_file, str) or not target_file.strip():
                raise _fail(f"{location}.FILE must be a non-empty relative path", source)
            target_path = Path(target_file)
            if target_path.is_absolute() or ".." in target_path.parts:
                raise _fail(f"{location}.FILE must not be absolute or escape the project root", source)  # noqa: E501
            normalized = target_path.as_posix()
            if normalized in seen_files:
                raise _fail(f"{location}.FILE duplicates another synchronization target", source)
            seen_files.add(normalized)
            if target_type in {"json", "shell"}:
                if not isinstance(target_key, str) or not target_key.strip() or any(not part for part in target_key.split(".")):  # noqa: E501
                    raise _fail(f"{location}.KEY is required and must be valid for {target_type} targets", source)  # noqa: E501
            elif target_key is not None:
                raise _fail(f"{location}.KEY is not used by {target_type} targets", source)
    if "METADATA" in data and not isinstance(data["METADATA"], dict):
        raise _fail("METADATA must be a JSON object", source)

    return data


def load_manifest(path: str | Path) -> dict[str, Any]:
    """Read a UTF-8 JSON manifest and validate it."""
    manifest_path = Path(path)
    try:
        raw = manifest_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise _fail(f"cannot read manifest: {exc}", manifest_path) from exc

    try:
        data = json.loads(raw, object_pairs_hook=_object_no_duplicates)
    except json.JSONDecodeError as exc:
        raise _fail(
            f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}",
            manifest_path,
        ) from exc
    except ValueError as exc:
        raise _fail(str(exc), manifest_path) from exc

    return validate_manifest_data(data, manifest_path)
