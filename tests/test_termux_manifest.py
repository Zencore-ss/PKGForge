import tomllib
from pathlib import Path

from ruamel.yaml import YAML


def test_termux_package_matches_project_version():
    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    manifest = YAML(typ="safe").load(root / "packaging/termux/pkgforge.yaml")
    assert manifest["control"]["Version"] == project["project"]["version"]
    assert manifest["data_files"]["share/man/man1/pkgforge.1"]["perm"] == "644"


def test_termux_installer_covers_python_dependencies():
    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    termux = root / "packaging/termux"
    manifest = YAML(typ="safe").load(termux / "pkgforge.yaml")
    depends = {item.strip().split()[0] for item in manifest["control"]["Depends"].split(",")}
    assert {"python", "python-pip", "python-rpds-py"} <= depends
    hooks = root / manifest["control_files_dir"]
    assert all((hooks / name).is_file() for name in ("postinst", "postrm"))
    lock = root / manifest["data_files"]["lib/pkgforge/requirements.txt"]["source"]
    pins = lock.read_text(encoding="utf-8").splitlines()
    assert all(" --hash=sha256:" in line for line in pins)
    names = {line.split("==")[0] for line in pins}
    assert {dep.split(">=")[0] for dep in project["project"]["dependencies"]} <= names
