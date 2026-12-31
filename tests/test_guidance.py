import json

from conftest import clone_example

from pkgforge.cli import main


def answers(monkeypatch, *values):
    choices = iter(values)
    monkeypatch.setattr("builtins.input", lambda prompt: next(choices))


def test_interactive_preserves_manifest_and_existing_mapping(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = clone_example()
    data["DEPENDENCIES"]["RUNTIME"] = ["known", "other", "tomli-w"]
    data["TARGETS"]["DEBIAN"]["DEPENDENCY_MAP"] = [
        {"DEPENDENCY": "known", "PACKAGE": "libknown"}
    ]
    manifest = tmp_path / "pkgforge.json"
    original = json.dumps(data)
    manifest.write_text(original)
    answers(monkeypatch, "invalid package", "libother", ":pip")
    assert main(["generate", "--backend", "debian", "--interactive"]) == 0
    assert manifest.read_text() == original
    assert "libknown, libother" in (tmp_path / "dist/debian/control").read_text()
    assert (tmp_path / "dist/debian/requirements.txt").read_text() == "tomli-w\n"


def test_mapping_can_cancel_before_build(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = clone_example()
    data["DEPENDENCIES"]["RUNTIME"] = ["unknown"]
    (tmp_path / "pkgforge.json").write_text(json.dumps(data))
    answers(monkeypatch, ":quit")
    assert main(["build", "--backend", "debian", "--interactive"]) == 2
    assert not (tmp_path / "dist").exists()
