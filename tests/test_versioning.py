import json
import subprocess
import tomllib

import pytest

from pkgforge.cli import EXAMPLE, _parser
from pkgforge.errors import PkgForgeError
from pkgforge.versioning import (
    CONFIG_NAME,
    initialize_semver_config,
    render_semver_config,
)


def test_config_uses_canonical_json_version_source():
    manifest = json.loads(json.dumps(EXAMPLE))
    text = render_semver_config(manifest, "pkgforge.json")
    assert 'type = "json"' in text
    assert 'file = "pkgforge.json"' in text
    assert 'key = "PROJECT.VERSION"' in text
    assert 'initial = "1.0.0"' in text
    config = tomllib.loads(text)
    assert config["version"]["source"]["key"] == "PROJECT.VERSION"


def test_config_maps_commit_rules_and_release_safety():
    manifest = json.loads(json.dumps(EXAMPLE))
    manifest["VERSIONING"].update(
        {
            "TAG_PREFIX": "release-",
            "REQUIRE_CONFIRMATION": True,
            "TEST_COMMANDS": ["pytest"],
            "COMMIT_TYPES": {"FEAT": "minor", "FIX": "patch", "DOCS": "ignore"},
        }
    )
    text = render_semver_config(manifest, "pkgforge.json")
    assert 'tag_prefix = "release-"' in text
    assert "require_confirmation = true" in text
    assert 'test_commands = ["pytest"]' in text
    assert 'docs = "ignore"' in text


def test_rejects_invalid_impact():
    manifest = json.loads(json.dumps(EXAMPLE))
    manifest["VERSIONING"]["COMMIT_TYPES"] = {"FEAT": "enormous"}
    with pytest.raises(PkgForgeError, match="COMMIT_TYPES.FEAT"):
        render_semver_config(manifest, "pkgforge.json")


def test_rejects_newline_in_toml_string():
    manifest = json.loads(json.dumps(EXAMPLE))
    manifest["VERSIONING"]["TAG_PREFIX"] = "v\n"
    with pytest.raises(PkgForgeError, match="newline"):
        render_semver_config(manifest, "pkgforge.json")


def test_initialization_requires_git_repository(tmp_path):
    path = tmp_path / "pkgforge.json"
    path.write_text(json.dumps(EXAMPLE), encoding="utf-8")
    with pytest.raises(PkgForgeError, match="not inside a Git repository"):
        initialize_semver_config(path)


def test_initialization_writes_config_and_refuses_overwrite(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    manifest_path = project / "pkgforge.json"
    manifest_path.write_text(json.dumps(EXAMPLE), encoding="utf-8")
    created = initialize_semver_config(manifest_path)
    assert created == project / CONFIG_NAME
    content = created.read_text(encoding="utf-8")
    assert 'key = "PROJECT.VERSION"' in content
    with pytest.raises(PkgForgeError, match="refusing to overwrite"):
        initialize_semver_config(manifest_path)


def test_version_cli_preserves_downstream_flags():
    args = _parser().parse_args(["version", "release", "--dry-run"])
    assert args.operation == "release"
    assert args.operation_args == ["--dry-run"]


def test_config_renders_manifest_sync_targets():
    manifest = json.loads(json.dumps(EXAMPLE))
    manifest["VERSIONING"]["SYNC_TARGETS"] = [
        {"TYPE": "text", "FILE": "VERSION"},
        {"TYPE": "json", "FILE": "metadata.json", "KEY": "project.version"},
        {"TYPE": "debian", "FILE": "debian/control"},
    ]
    config = tomllib.loads(render_semver_config(manifest, "pkgforge.json"))
    assert config["sync"]["targets"] == [
        {"type": "text", "file": "VERSION"},
        {"type": "json", "file": "metadata.json", "key": "project.version"},
        {"type": "debian", "file": "debian/control"},
    ]


@pytest.mark.parametrize("target", [
    {"TYPE": "yaml", "FILE": "version.yml"},
    {"TYPE": "text", "FILE": "../VERSION"},
    {"TYPE": "json", "FILE": "metadata.json"},
    {"TYPE": "text", "FILE": "/tmp/VERSION"},
])
def test_rejects_unsafe_or_unsupported_sync_targets(target):
    manifest = json.loads(json.dumps(EXAMPLE))
    manifest["VERSIONING"]["SYNC_TARGETS"] = [target]
    with pytest.raises(PkgForgeError):
        render_semver_config(manifest, "pkgforge.json")
