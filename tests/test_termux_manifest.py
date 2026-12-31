import tomllib
from pathlib import Path

from ruamel.yaml import YAML


def test_termux_package_matches_project_version():
    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    manifest = YAML(typ="safe").load(root / "packaging/termux/pkgforge.yaml")
    assert manifest["control"]["Version"] == project["project"]["version"]
    assert manifest["data_files"]["share/man/man1/pkgforge.1"]["perm"] == "644"
