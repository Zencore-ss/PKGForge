"""Optional SemVer Forge adapter for canonical pkgForge JSON metadata.

SemVer Forge remains a separately installed companion CLI. This adapter creates its
configuration from the canonical manifest and invokes it without a shell.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .errors import PkgForgeError
from .manifest import load_manifest

CONFIG_NAME = ".semver-forge.toml"
SEMVER_COMMANDS = {
    "doctor",
    "init",
    "install",
    "uninstall",
    "current",
    "status",
    "history",
    "check",
    "verify-tag",
    "verify-release",
    "validate",
    "compare",
    "bump",
    "next",
    "sync",
    "release",
    "changelog",
}
_COMMIT_TYPE = re.compile(r"^[a-z][a-z0-9-]*$")
_IMPACT = {"ignore", "patch", "minor", "major"}


def _toml_string(value: str) -> str:
    """Encode a string as a TOML basic string using compatible JSON escaping."""
    return json.dumps(value, ensure_ascii=False)


def _toml_array(values: list[str]) -> str:
    return "[" + ", ".join(_toml_string(value) for value in values) + "]"


def _get_string(
    settings: dict[str, Any], key: str, default: str, *, allow_empty: bool = False
) -> str:
    value = settings.get(key, default)
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        expected = "string" if allow_empty else "non-empty string"
        raise PkgForgeError(f"VERSIONING.{key} must be a {expected}")
    if "\n" in value or "\r" in value:
        raise PkgForgeError(f"VERSIONING.{key} must not contain newline characters")
    return value


def _get_bool(settings: dict[str, Any], key: str, default: bool) -> bool:
    value = settings.get(key, default)
    if type(value) is not bool:
        raise PkgForgeError(f"VERSIONING.{key} must be a boolean")
    return value


def _get_string_list(settings: dict[str, Any], key: str, default: list[str]) -> list[str]:
    value = settings.get(key, default)
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item.strip() for item in value
    ):
        raise PkgForgeError(f"VERSIONING.{key} must be an array of non-empty strings")
    if any("\n" in item or "\r" in item for item in value):
        raise PkgForgeError(f"VERSIONING.{key} entries must not contain newline characters")
    return value


def find_git_root(start: str | Path = ".") -> Path:
    """Find the Git worktree root without invoking a shell."""
    directory = Path(start).expanduser().resolve()
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=directory,
            check=False,
            text=True,
            capture_output=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PkgForgeError(f"unable to inspect Git repository: {exc}") from exc
    if result.returncode != 0:
        raise PkgForgeError(f"{directory} is not inside a Git repository")
    return Path(result.stdout.strip()).resolve()


def render_semver_config(
    manifest: dict[str, Any], manifest_relative_path: str
) -> str:
    """Render a SemVer Forge TOML configuration using pkgForge metadata as source."""
    project = manifest["PROJECT"]
    settings = manifest.get("VERSIONING", {})
    if not isinstance(settings, dict):
        raise PkgForgeError("VERSIONING must be a JSON object")

    strategy = settings.get("STRATEGY", "semantic_versioning")
    if strategy != "semantic_versioning":
        raise PkgForgeError(
            "VERSIONING.STRATEGY must be 'semantic_versioning' to use SemVer Forge"
        )

    tag_prefix = _get_string(settings, "TAG_PREFIX", "v", allow_empty=True)
    require_clean = _get_bool(settings, "REQUIRE_CLEAN", True)
    baseline = _get_string(settings, "BASELINE", "", allow_empty=True)
    breaking_changes = _get_bool(settings, "BREAKING_CHANGES", True)
    unknown_commit = _get_string(settings, "UNKNOWN_COMMIT", "ignore")
    merge_commits = _get_string(settings, "MERGE_COMMITS", "ignore")
    if unknown_commit not in {"ignore", "patch", "minor", "major"}:
        raise PkgForgeError(
            "VERSIONING.UNKNOWN_COMMIT must be ignore, patch, minor, or major"
        )
    if merge_commits not in {"ignore", "patch", "minor", "major"}:
        raise PkgForgeError(
            "VERSIONING.MERGE_COMMITS must be ignore, patch, minor, or major"
        )

    ignored_types = _get_string_list(
        settings,
        "IGNORED_TYPES",
        ["docs", "style", "refactor", "test", "build", "ci", "chore"],
    )
    raw_types = settings.get(
        "COMMIT_TYPES",
        {"FEAT": "minor", "FIX": "patch", "PERF": "patch", "REVERT": "patch"},
    )
    if not isinstance(raw_types, dict):
        raise PkgForgeError("VERSIONING.COMMIT_TYPES must be a JSON object")
    commit_types: list[tuple[str, str]] = []
    for key, impact in raw_types.items():
        normalized = key.lower()
        if not _COMMIT_TYPE.fullmatch(normalized):
            raise PkgForgeError(
                f"VERSIONING.COMMIT_TYPES key {key!r} is not a valid Conventional Commit type"
            )
        if not isinstance(impact, str) or impact not in _IMPACT:
            raise PkgForgeError(
                f"VERSIONING.COMMIT_TYPES.{key} must be ignore, patch, minor, or major"
            )
        commit_types.append((normalized, impact))

    commit_version = _get_bool(settings, "COMMIT_VERSION", True)
    annotated_tag = _get_bool(settings, "ANNOTATED_TAG", True)
    notes_file = _get_string(settings, "NOTES_FILE", "CHANGELOG.md", allow_empty=True)
    require_confirmation = _get_bool(settings, "REQUIRE_CONFIRMATION", True)
    release_when_no_changes = _get_bool(settings, "RELEASE_WHEN_NO_CHANGES", False)
    test_commands = _get_string_list(settings, "TEST_COMMANDS", [])
    build_commands = _get_string_list(settings, "BUILD_COMMANDS", [])
    artifact_paths = _get_string_list(settings, "ARTIFACT_PATHS", [])
    sync_targets = settings.get("SYNC_TARGETS", [])
    if not isinstance(sync_targets, list):
        raise PkgForgeError("VERSIONING.SYNC_TARGETS must be an array of objects")
    rendered_targets: list[str] = []
    seen_target_files: set[str] = set()
    for index, target in enumerate(sync_targets):
        label = f"VERSIONING.SYNC_TARGETS[{index}]"
        if not isinstance(target, dict) or set(target) - {"TYPE", "FILE", "KEY"}:
            raise PkgForgeError(f"{label} must contain only TYPE, FILE, and optional KEY")
        target_type, target_file, target_key = target.get("TYPE"), target.get("FILE"), target.get("KEY")  # noqa: E501
        if target_type not in {"text", "json", "shell", "debian"}:
            raise PkgForgeError(f"{label}.TYPE must be text, json, shell, or debian")
        if not isinstance(target_file, str) or not target_file.strip():
            raise PkgForgeError(f"{label}.FILE must be a non-empty relative path")
        target_path = Path(target_file)
        if target_path.is_absolute() or ".." in target_path.parts:
            raise PkgForgeError(f"{label}.FILE must not be absolute or escape the project root")
        normalized_file = target_path.as_posix()
        if normalized_file in seen_target_files:
            raise PkgForgeError(f"{label}.FILE duplicates another synchronization target")
        seen_target_files.add(normalized_file)
        if target_type in {"json", "shell"}:
            if not isinstance(target_key, str) or not target_key.strip() or any(not part for part in target_key.split(".")):  # noqa: E501
                raise PkgForgeError(f"{label}.KEY is required and must be valid for {target_type} targets")  # noqa: E501
        elif target_key is not None:
            raise PkgForgeError(f"{label}.KEY is not used by {target_type} targets")
        fields = [f"type = {_toml_string(target_type)}", f"file = {_toml_string(normalized_file)}"]
        if target_key is not None:
            fields.append(f"key = {_toml_string(target_key)}")
        rendered_targets.append("{ " + ", ".join(fields) + " }")

    lines = [
        "[project]",
        f"name = {_toml_string(project['NAME'])}",
        f"description = {_toml_string(project.get('DESCRIPTION', ''))}",
        "",
        "[version]",
        f"initial = {_toml_string(project['VERSION'])}",
        (
            "source = { type = \"json\", "
            f"file = {_toml_string(manifest_relative_path)}, "
            'key = "PROJECT.VERSION" }'
        ),
        "",
        "[git]",
        f"tag_prefix = {_toml_string(tag_prefix)}",
        f"require_clean = {str(require_clean).lower()}",
        *([f"baseline = {_toml_string(baseline)}"] if baseline else []),
        f"unknown_commit = {_toml_string(unknown_commit)}",
        f"merge_commits = {_toml_string(merge_commits)}",
        "",
        "[commits]",
        f"breaking_changes = {str(breaking_changes).lower()}",
        f"ignored_types = {_toml_array(ignored_types)}",
        f"unknown = {_toml_string(unknown_commit)}",
        "",
        "[commits.types]",
    ]
    lines.extend(f"{key} = {_toml_string(impact)}" for key, impact in commit_types)
    lines.extend(
        [
            "",
            "[sync]",
            "targets = [" + ", ".join(rendered_targets) + "]",
            "",
            "[release]",
            f"commit_version = {str(commit_version).lower()}",
            f"annotated_tag = {str(annotated_tag).lower()}",
            f"notes_file = {_toml_string(notes_file)}",
            f"require_confirmation = {str(require_confirmation).lower()}",
            f"release_when_no_changes = {str(release_when_no_changes).lower()}",
            f"test_commands = {_toml_array(test_commands)}",
            f"build_commands = {_toml_array(build_commands)}",
            f"artifact_paths = {_toml_array(artifact_paths)}",
            "",
        ]
    )
    return "\n".join(lines)


def initialize_semver_config(manifest_path: str | Path = "pkgforge.json") -> Path:
    """Create .semver-forge.toml from pkgForge metadata, refusing to overwrite."""
    path = Path(manifest_path).expanduser().resolve()
    manifest = load_manifest(path)
    root = find_git_root(path.parent)
    try:
        relative_manifest = path.relative_to(root).as_posix()
    except ValueError as exc:
        raise PkgForgeError(
            f"manifest {path} is outside the Git repository root {root}"
        ) from exc

    config_path = root / CONFIG_NAME
    if config_path.exists() or config_path.is_symlink():
        raise PkgForgeError(
            f"refusing to overwrite existing SemVer Forge configuration: {config_path}"
        )
    content = render_semver_config(manifest, relative_manifest)
    try:
        with config_path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
    except OSError as exc:
        raise PkgForgeError(f"cannot create {config_path}: {exc}") from exc
    return config_path


def run_semver_forge(root: str | Path, arguments: Sequence[str]) -> int:
    """Invoke the companion SemVer Forge CLI directly, with no shell."""
    project_root = Path(root).resolve()
    override = os.environ.get("PKGFORGE_SEMVER_FORGE")
    executable = override or shutil.which("semver-forge")
    if executable:
        command = [executable, "--project", str(project_root), *arguments]
    else:
        try:
            import importlib.util

            module_available = importlib.util.find_spec("semver_forge") is not None
        except (ImportError, ValueError):
            module_available = False
        if not module_available:
            raise PkgForgeError(
                "SemVer Forge was not found. Install the companion tool from the "
                "semver-forge archive or set PKGFORGE_SEMVER_FORGE to its launcher path."
            )
        command = [
            sys.executable,
            "-m",
            "semver_forge",
            "--project",
            str(project_root),
            *arguments,
        ]

    try:
        result = subprocess.run(command, cwd=project_root, check=False)
    except OSError as exc:
        raise PkgForgeError(f"could not execute SemVer Forge: {exc}") from exc
    return result.returncode
