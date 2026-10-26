import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from pkgforge.cli import EXAMPLE
from pkgforge.engine import build_deb, check_toolchains, list_backends
from pkgforge.errors import GenerationError
from pkgforge.manifest import validate_manifest_data


def _write_project(root: Path) -> Path:
    payload = root / "payload" / "bin"
    payload.mkdir(parents=True)
    (payload / "example").write_text("#!/bin/sh\necho pkgforge\n", encoding="utf-8")
    data = json.loads(json.dumps(EXAMPLE))
    data["TARGETS"]["DEBIAN"].update(
        {
            "PROFILE": "debian",
            "FILES_DIR": "payload",
            "DATA_FILES": [
                {"SOURCE": "bin/example", "DESTINATION": "bin/example"}
            ],
        }
    )
    validate_manifest_data(data)
    path = root / "pkgforge.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_debian_profile_builds_with_dpkg_deb_not_termux_tool(tmp_path, monkeypatch):
    manifest = _write_project(tmp_path)
    calls: list[list[str]] = []

    def fake_which(command: str) -> str | None:
        return f"/usr/bin/{command}" if command == "dpkg-deb" else None

    def fake_run(args, **kwargs):
        calls.append(args)
        if args[1] == "--build":
            staging = Path(args[3])
            assert (staging / "DEBIAN" / "control").is_file()
            assert (staging / "usr" / "bin" / "example").read_text(
                encoding="utf-8"
            ).startswith("#!/bin/sh")
            Path(args[4]).write_bytes(b"fake-deb")
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        if args[1] == "--contents":
            return SimpleNamespace(
                returncode=0, stdout="./usr/bin/example\n", stderr=""
            )
        if args[1] == "--field":
            return SimpleNamespace(
                returncode=0,
                stdout=(
                    "Package: exampleapp\nVersion: 1.0.0\nArchitecture: all\n"
                ),
                stderr="",
            )
        return SimpleNamespace(returncode=0, stdout="valid archive\n", stderr="")

    monkeypatch.setattr("pkgforge.engine.shutil.which", fake_which)
    monkeypatch.setattr(subprocess, "run", fake_run)

    artifact = build_deb(manifest, tmp_path / "dist")

    assert artifact.is_file()
    assert calls[0][0] == "/usr/bin/dpkg-deb"
    assert calls[0][1:3] == ["--build", "--root-owner-group"]
    assert all("termux-create-package" not in call[0] for call in calls)


def test_debian_doctor_reports_only_dpkg_deb(monkeypatch):
    seen: list[str] = []
    monkeypatch.setattr(
        "pkgforge.engine.shutil.which",
        lambda command: seen.append(command) or "/usr/bin/dpkg-deb",
    )

    report = check_toolchains("debian")

    assert report["AVAILABLE"] is True
    assert seen == ["dpkg-deb"]


def test_backend_capabilities_advertise_both_deb_profiles():
    debian = next(item for item in list_backends() if item["NAME"] == "debian")

    assert debian["BUILD_SUPPORTED"] is True
    assert debian["BUILD_PROFILES"] == ["debian", "termux"]


def test_debian_build_refuses_existing_artifact(tmp_path, monkeypatch):
    manifest = _write_project(tmp_path)
    output = tmp_path / "dist"
    output.mkdir()
    existing = output / "exampleapp_1.0.0_all.deb"
    existing.write_bytes(b"keep")
    monkeypatch.setattr(
        "pkgforge.engine.shutil.which", lambda command: "/usr/bin/dpkg-deb"
    )

    with pytest.raises(GenerationError, match="refusing to overwrite"):
        build_deb(manifest, output)

    assert existing.read_bytes() == b"keep"
