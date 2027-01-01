import shutil
import subprocess

import pytest

from pkgforge.cli import main
from pkgforge.manifest import load_manifest

RECIPE = """\
control:
  Package: example-cli
  Architecture: all
  Depends: python
data_files:
  lib/example/start:
    source: entry.zsh
    perm: '755'
    symlink_destinations: [bin/example]
  bin/example2:
    source: wrapper
    perm: '755'
  lib/python3.14/site-packages/tool:
    source: tool
    source_recurse: true
"""


def project(root):
    (root / "example-termux.yaml").write_text(RECIPE)
    (root / "entry.zsh").write_text("#!/usr/bin/env zsh\n")
    (root / "wrapper").write_text('#!/data/termux/sh\nexec python -m tool.cli "$@"\n')
    (root / "tool").mkdir()
    (root / "tool/cli.py").write_text("def main(): return 0\n")


def test_init_discovers_declared_commands(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    project(tmp_path)
    assert main(["init"]) == 0
    data = load_manifest("pkgforge.toml")
    target = data["TARGETS"]["DEBIAN"]
    assert target["PROFILE"] == "debian"
    assert target["DEPENDS"] == ["python3", "zsh"]
    assert target["PYTHON_ENTRY_POINT"] == "tool.cli:main"
    assert data["BUILD"]["ENTRY_POINT"] == "example2"
    assert target["DATA_FILES"][0]["COMMAND_ALIASES"] == ["example"]
    assert target["DATA_FILES"][1]["DESTINATION"] == "lib/example-cli/app/tool"


@pytest.mark.skipif(not shutil.which("dpkg-deb"), reason="requires dpkg-deb")
def test_build_starter_without_rewriting(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    project(tmp_path)
    manifest = tmp_path / "pkgforge.toml"
    manifest.write_text("""SCHEMA_VERSION = 1
[PROJECT]
NAME = "example"
VERSION = "1.0"
LICENSE = "MIT"
DESCRIPTION = "Example"
[BUILD]
LANGUAGE = "unknown"
SYSTEM = "unknown"
[DEPENDENCIES]
[TARGETS.DEBIAN]
ENABLED = true
[PACKAGING]
GENERATE_ONLY = true
""")
    before = manifest.read_bytes()
    assert main(["build", "--backend", "debian"]) == 0
    assert manifest.read_bytes() == before
    deb = next((tmp_path / "dist").glob("*.deb"))
    assert subprocess.check_output(
        ["dpkg-deb", "-f", deb, "Depends"], text=True, timeout=15
    ).strip() == "python3, zsh"


@pytest.mark.parametrize("replacement", ["../outside", "/etc/passwd", "missing"])
def test_invalid_source_leaves_no_manifest(tmp_path, monkeypatch, replacement):
    monkeypatch.chdir(tmp_path)
    project(tmp_path)
    (tmp_path / "example-termux.yaml").write_text(RECIPE.replace("entry.zsh", replacement))
    assert main(["init"]) == 2
    assert not (tmp_path / "pkgforge.toml").exists()


def test_validate_distinguishes_structure_from_payload(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["init"]) == 0
    assert main(["validate"]) == 0
    output = capsys.readouterr()
    assert "no Debian payload" in output.err
    assert "Valid manifest structure" in output.out
