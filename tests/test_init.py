from pkgforge.cli import main
from pkgforge.manifest import load_manifest

PYPROJECT = """\
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "demo-app"
version = "2.3.4"
description = "Demo application"
license = "MIT"
authors = [{ name = "Ada Lovelace", email = "ada@example.com" }]
dependencies = ["requests>=2"]

[project.optional-dependencies]
dev = ["pytest>=8"]

[project.urls]
Homepage = "https://example.com/demo"

[project.scripts]
demo-app = "demo_app.cli:main"
"""


def test_init_defaults_to_pkgforge_toml_in_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    assert main(["init"]) == 0
    data = load_manifest(tmp_path / "pkgforge.toml")
    assert data["PROJECT"]["NAME"] == "demo-app"
    assert data["PROJECT"]["VERSION"] == "2.3.4"
    assert data["PROJECT"]["DESCRIPTION"] == "Demo application"
    assert data["PROJECT"]["LICENSE"] == "MIT"
    assert data["PROJECT"]["MAINTAINER"] == "Ada Lovelace <ada@example.com>"
    assert data["PROJECT"]["HOMEPAGE"] == "https://example.com/demo"
    assert data["BUILD"] == {
        "LANGUAGE": "python",
        "SYSTEM": "setuptools",
        "ENTRY_POINT": "demo-app",
    }
    assert data["DEPENDENCIES"]["BUILD"] == ["setuptools>=68"]
    assert data["DEPENDENCIES"]["RUNTIME"] == ["requests>=2"]
    assert data["DEPENDENCIES"]["OPTIONAL"] == ["pytest>=8"]


def test_init_explicit_path_derives_from_parent_directory(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    (project / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    assert main(["init", str(project / "pkgforge.toml")]) == 0
    data = load_manifest(project / "pkgforge.toml")
    assert data["PROJECT"]["NAME"] == "demo-app"


def test_init_falls_back_to_directory_defaults_without_metadata(tmp_path):
    assert main(["init", str(tmp_path / "pkgforge.toml")]) == 0
    data = load_manifest(tmp_path / "pkgforge.toml")
    assert data["PROJECT"]["NAME"] == tmp_path.name
    assert data["PROJECT"]["VERSION"] == "0.1.0"
    assert data["PROJECT"]["LICENSE"] == "unknown"


def test_init_refuses_to_overwrite_existing_file(tmp_path):
    target = tmp_path / "pkgforge.toml"
    target.write_text("{}", encoding="utf-8")
    assert main(["init", str(target)]) == 2
    assert target.read_text(encoding="utf-8") == "{}"


MASTER = """\
[project]
name = "master-app"
version = "9.9.9"
description = "Master config wins"
license = "BSD-3-Clause"
maintainer = "Master Maintainer <master@example.com>"
homepage = "https://example.com/master"
"""


def test_init_prefers_master_config_over_pyproject(tmp_path):
    (tmp_path / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    (tmp_path / ".forge.toml").write_text(MASTER, encoding="utf-8")
    assert main(["init", str(tmp_path / "pkgforge.toml")]) == 0
    data = load_manifest(tmp_path / "pkgforge.toml")
    assert data["PROJECT"]["NAME"] == "master-app"
    assert data["PROJECT"]["VERSION"] == "9.9.9"
    assert data["PROJECT"]["DESCRIPTION"] == "Master config wins"
    assert data["PROJECT"]["LICENSE"] == "BSD-3-Clause"
    assert data["PROJECT"]["MAINTAINER"] == "Master Maintainer <master@example.com>"
    assert data["PROJECT"]["HOMEPAGE"] == "https://example.com/master"


def test_init_master_config_falls_back_for_missing_fields(tmp_path):
    (tmp_path / ".forge.toml").write_text('[project]\nname = "only-name"\n', encoding="utf-8")
    assert main(["init", str(tmp_path / "pkgforge.toml")]) == 0
    data = load_manifest(tmp_path / "pkgforge.toml")
    assert data["PROJECT"]["NAME"] == "only-name"
    assert data["PROJECT"]["VERSION"] == "0.1.0"
    assert data["PROJECT"]["LICENSE"] == "unknown"


def test_init_rejects_invalid_master_config(tmp_path):
    (tmp_path / ".forge.toml").write_text("[project\nname = ", encoding="utf-8")
    assert main(["init", str(tmp_path / "pkgforge.toml")]) == 2
    assert not (tmp_path / "pkgforge.toml").exists()


def test_legacy_json_path_still_round_trips(tmp_path):
    path = tmp_path / "pkgforge.json"
    assert main(["init", str(path)]) == 0
    assert load_manifest(path)["PROJECT"]["NAME"] == tmp_path.name


def test_validate_rejects_duplicate_toml_fields(tmp_path, capsys):
    path = tmp_path / "pkgforge.toml"
    path.write_text("SCHEMA_VERSION = 1\nSCHEMA_VERSION = 1\n", encoding="utf-8")
    assert main(["validate", str(path)]) == 2
    assert "invalid TOML" in capsys.readouterr().err
