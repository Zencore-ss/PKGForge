"""Load and validate pkgForge TOML and legacy JSON manifests."""

from __future__ import annotations

import json
import re
import tomllib
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker, SchemaError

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

    debian = targets.get("DEBIAN", {})
    pip_deps = debian.get("PIP_DEPENDENCIES", [])
    for requirement in pip_deps:
        if not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._-]*(?:\[[A-Za-z0-9._,-]+\])?"
            r"(?: *(?:===|==|!=|~=|>=|<=|>|<) *[A-Za-z0-9.*+!_-]+ *,?)*",
            requirement,
        ):
            raise _fail(f"unsupported pip requirement: {requirement!r}", source)
    if not pip_deps and (debian.get("WHEELHOUSE") or debian.get("PIP_NO_DEPS")):
        raise _fail("WHEELHOUSE and PIP_NO_DEPS require PIP_DEPENDENCIES", source)
    mapped = {item["DEPENDENCY"] for item in debian.get("DEPENDENCY_MAP", [])}
    if mapped.intersection(pip_deps):
        raise _fail("a dependency cannot use both pip and a native mapping", source)

    if "VERSIONING" in data and not isinstance(data["VERSIONING"], dict):
        raise _fail("VERSIONING must be a JSON object", source)
    if "METADATA" in data and not isinstance(data["METADATA"], dict):
        raise _fail("METADATA must be a JSON object", source)

    return data


def load_manifest(path: str | Path) -> dict[str, Any]:
    """Read a UTF-8 TOML or legacy JSON manifest and validate it."""
    manifest_path = Path(path)
    try:
        raw = manifest_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise _fail(f"cannot read manifest: {exc}", manifest_path) from exc

    try:
        if manifest_path.suffix.lower() == ".toml":
            data = tomllib.loads(raw)
        else:
            data = json.loads(raw, object_pairs_hook=_object_no_duplicates)
    except tomllib.TOMLDecodeError as exc:
        raise _fail(f"invalid TOML: {exc}", manifest_path) from exc
    except json.JSONDecodeError as exc:
        raise _fail(
            f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}",
            manifest_path,
        ) from exc
    except ValueError as exc:
        raise _fail(str(exc), manifest_path) from exc

    return validate_manifest_data(data, manifest_path)
