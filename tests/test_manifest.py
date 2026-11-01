import json
from pathlib import Path

import pytest

from pkgforge.cli import EXAMPLE
from pkgforge.errors import ManifestError
from pkgforge.manifest import load_manifest, validate_manifest_data


def clone_example():
    return json.loads(json.dumps(EXAMPLE))


def test_example_manifest_is_valid():
    assert validate_manifest_data(clone_example())["SCHEMA_VERSION"] == 1


def test_rejects_lowercase_keys():
    data = clone_example()
    data["PROJECT"]["name"] = data["PROJECT"].pop("NAME")
    with pytest.raises(ManifestError, match="UPPERCASE_SNAKE_CASE"):
        validate_manifest_data(data)


def test_rejects_missing_section():
    data = clone_example()
    del data["TARGETS"]
    with pytest.raises(ManifestError, match="schema violation"):
        validate_manifest_data(data)


def test_rejects_unknown_top_level_key():
    data = clone_example()
    data["TYPO"] = {}
    with pytest.raises(ManifestError, match="schema violation"):
        validate_manifest_data(data)


def test_rejects_unknown_project_key():
    data = clone_example()
    data["PROJECT"]["EXTRA_FIELD"] = "not defined by schema v1"
    with pytest.raises(ManifestError, match="schema violation"):
        validate_manifest_data(data)


def test_rejects_wrong_field_type():
    data = clone_example()
    data["PROJECT"]["VERSION"] = 123
    with pytest.raises(ManifestError, match="schema violation"):
        validate_manifest_data(data)


def test_rejects_boolean_schema_version():
    data = clone_example()
    data["SCHEMA_VERSION"] = True
    with pytest.raises(ManifestError, match="schema violation"):
        validate_manifest_data(data)


def test_rejects_wrong_schema_version():
    data = clone_example()
    data["SCHEMA_VERSION"] = 22
    with pytest.raises(ManifestError, match="schema violation"):
        validate_manifest_data(data)


def test_loads_from_disk(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(EXAMPLE), encoding="utf-8")
    assert load_manifest(path)["PROJECT"]["NAME"] == "ExampleApp"


def test_reports_json_location(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text('{"SCHEMA_VERSION":', encoding="utf-8")
    with pytest.raises(ManifestError, match="line 1, column"):
        load_manifest(path)


def test_rejects_duplicate_json_keys(tmp_path):
    path = tmp_path / "duplicate.json"
    path.write_text(
        '{"SCHEMA_VERSION":1,"PROJECT":{},"PROJECT":{}}',
        encoding="utf-8",
    )
    with pytest.raises(ManifestError, match="duplicate JSON object key"):
        load_manifest(path)


def test_accepts_legacy_versioning_metadata_without_integrating_version_engine():
    data = clone_example()
    data["VERSIONING"] = {"STRATEGY": "semantic_versioning"}
    assert validate_manifest_data(data)["VERSIONING"]["STRATEGY"] == "semantic_versioning"



def test_termux_example_manifest_is_valid():
    root = Path(__file__).resolve().parents[1]
    manifest_path = root / "examples" / "termux.pkgforge.json"
    data = load_manifest(manifest_path)
    assert data["TARGETS"]["DEBIAN"]["PROFILE"] == "termux"
    assert data["TARGETS"]["DEBIAN"]["DATA_FILES"]
