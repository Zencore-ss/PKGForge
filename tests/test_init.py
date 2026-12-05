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


def test_init_defaults_to_pkgforge_json_in_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    assert main(["init"]) == 0
    data = load_manifest(tmp_path / "pkgforge.json")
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
    assert main(["init", str(project / "pkgforge.json")]) == 0
    data = load_manifest(project / "pkgforge.json")
    assert data["PROJECT"]["NAME"] == "demo-app"


def test_init_falls_back_to_directory_defaults_without_metadata(tmp_path):
    assert main(["init", str(tmp_path / "pkgforge.json")]) == 0
    data = load_manifest(tmp_path / "pkgforge.json")
    assert data["PROJECT"]["NAME"] == tmp_path.name
    assert data["PROJECT"]["VERSION"] == "0.1.0"
    assert data["PROJECT"]["LICENSE"] == "unknown"


def test_init_refuses_to_overwrite_existing_file(tmp_path):
    target = tmp_path / "pkgforge.json"
    target.write_text("{}", encoding="utf-8")
    assert main(["init", str(target)]) == 2
    assert target.read_text(encoding="utf-8") == "{}"
