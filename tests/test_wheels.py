import json
import shutil
import subprocess
from zipfile import ZipFile

import pytest
from conftest import clone_example

from pkgforge.engine import build_deb, generate
from pkgforge.errors import GenerationError, ManifestError
from pkgforge.manifest import validate_manifest_data


def wheel_project():
    data = clone_example()
    data["DEPENDENCIES"]["RUNTIME"] = ["demo_dep>=1", "native"]
    data["TARGETS"]["DEBIAN"].update(
        PIP_DEPENDENCIES=["demo_dep>=1"],
        DEPENDENCY_MAP=[{"DEPENDENCY": "native", "PACKAGE": "python-native"}],
        DEPENDS=["libdemo"],
        WHEELHOUSE="wheels",
        DATA_FILES=[{"SOURCE": "app", "DESTINATION": "bin/example"}],
    )
    return data


def test_mixed_dependencies_generate_offline(tmp_path):
    data = validate_manifest_data(wheel_project())
    generate(data, "debian", tmp_path)
    assert (tmp_path / "debian/requirements.txt").read_text() == "demo_dep>=1\n"
    control = (tmp_path / "debian/control").read_text()
    assert "Depends: python-native, libdemo, python3" in control


@pytest.mark.parametrize("value", ["--target", "../foo", "x @ https://example.org", "x\ny"])
def test_reject_pip_options_and_paths(value):
    data = wheel_project()
    data["TARGETS"]["DEBIAN"]["PIP_DEPENDENCIES"] = [value]
    with pytest.raises(ManifestError):
        validate_manifest_data(data)


def test_conflict_and_missing_wheelhouse(tmp_path):
    data = wheel_project()
    deps = data["TARGETS"]["DEBIAN"]["PIP_DEPENDENCIES"]
    deps.append("native")
    with pytest.raises(ManifestError, match="both pip"):
        validate_manifest_data(data)
    deps.pop()
    (tmp_path / "app").touch()
    path = tmp_path / "pkgforge.json"
    path.write_text(json.dumps(data))
    with pytest.raises(GenerationError, match="WHEELHOUSE"):
        build_deb(path, tmp_path / "out")


@pytest.mark.parametrize("profile", ["debian", "termux"])
def test_real_package_with_local_wheel(tmp_path, profile):
    if not shutil.which("dpkg-deb") or (
        profile == "termux" and not shutil.which("termux-create-package")
    ):
        pytest.skip("native builder not available")
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    info = "demo_dep-1.0.dist-info"
    with ZipFile(wheels / "demo_dep-1.0-py3-none-any.whl", "w") as wheel:
        wheel.writestr("demo_dep.py", "VERSION = '1.0'\n")
        wheel.writestr(f"{info}/WHEEL", "Wheel-Version: 1.0\nTag: py3-none-any\n")
        wheel.writestr(f"{info}/METADATA", "Metadata-Version: 2.1\nName: demo-dep\nVersion: 1.0\n")
        wheel.writestr(f"{info}/RECORD", "demo_dep.py,,\n")
    data = wheel_project()
    data["TARGETS"]["DEBIAN"]["PROFILE"] = profile
    (tmp_path / "app").touch()
    path = tmp_path / "pkgforge.json"
    path.write_text(json.dumps(data))
    artifact = build_deb(path, tmp_path / "out")
    listing = subprocess.check_output(["dpkg-deb", "-c", str(artifact)], text=True)
    assert "lib/exampleapp/deps/demo_dep.py" in listing
