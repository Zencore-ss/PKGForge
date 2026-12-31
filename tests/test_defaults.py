import json

import tomli_w
from conftest import clone_example

from pkgforge.cli import main


def test_manifest_precedence(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["validate"]) == 2
    legacy = tmp_path / "pkgforge.json"
    legacy.write_text(json.dumps(clone_example()))
    assert main(["validate"]) == 0
    (tmp_path / "pkgforge.toml").write_text("[")
    assert main(["inspect"]) == 2
    assert main(["inspect", str(legacy)]) == 0


def test_output_is_manifest_relative(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = clone_example()
    data["PACKAGING"]["OUTPUT_DIRECTORY"] = "out"
    (tmp_path / "nested").mkdir()
    path = tmp_path / "nested/pkgforge.toml"
    path.write_text(tomli_w.dumps(data))
    assert main(["generate", str(path), "--backend", "debian"]) == 0
    assert (path.parent / "out/debian/control").exists()
    assert main(["generate", str(path), "--backend", "debian", "--output", "here"]) == 0
    assert (tmp_path / "here/debian/control").exists()
