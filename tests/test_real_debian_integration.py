import json
import os
import shutil
import subprocess

import pytest

from pkgforge.engine import build_deb


@pytest.mark.skipif(shutil.which("dpkg-deb") is None, reason="dpkg-deb is unavailable")
def test_debian_profile_builds_and_inspects_real_deb(tmp_path):
    project = tmp_path / "project"
    payload = project / "payload" / "bin"
    payload.mkdir(parents=True)
    executable = payload / "example"
    executable.write_text("#!/bin/sh\necho pkgforge\n", encoding="utf-8")
    executable.chmod(0o600)

    manifest = {
        "SCHEMA_VERSION": 1,
        "PROJECT": {
            "NAME": "ExampleApp",
            "VERSION": "1.0.0",
            "DESCRIPTION": "A native Debian integration test",
            "LICENSE": "MIT",
            "MAINTAINER": "PkgForge Test <pkgforge@example.invalid>",
        },
        "BUILD": {"LANGUAGE": "shell", "SYSTEM": "none"},
        "DEPENDENCIES": {"BUILD": [], "RUNTIME": [], "OPTIONAL": []},
        "TARGETS": {
            "DEBIAN": {
                "ENABLED": True,
                "PROFILE": "debian",
                "ARCHITECTURE": "all",
                "FILES_DIR": "payload",
                "DATA_FILES": [
                    {"SOURCE": "bin/example", "DESTINATION": "bin/example",
                     "EXECUTABLE": True, "COMMAND_ALIASES": ["short"]}
                ],
            }
        },
        "PACKAGING": {"GENERATE_ONLY": False, "VALIDATE_ARTIFACTS": True},
    }
    manifest_path = project / "pkgforge.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    artifact = build_deb(manifest_path, tmp_path / "dist")

    assert artifact.is_file()
    fields = subprocess.run(
        ["dpkg-deb", "--field", str(artifact), "Package", "Version", "Architecture"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    assert fields == [
        "Package: exampleapp",
        "Version: 1.0.0",
        "Architecture: all",
    ]

    contents = subprocess.run(
        ["dpkg-deb", "--contents", str(artifact)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert "./usr/bin/example" in contents
    assert "./usr/bin/short -> example" in contents
    assert any(line.startswith("-rwxr-xr-x") and line.endswith("/example")
               for line in contents.splitlines())


@pytest.mark.skipif(shutil.which("dpkg-deb") is None, reason="dpkg-deb is unavailable")
def test_checked_in_debian_example_builds_and_contains_payload(tmp_path):
    from pathlib import Path

    repository = Path(__file__).resolve().parents[1]
    manifest = repository / "examples" / "debian.pkgforge.toml"

    previous = os.umask(0o077)
    try:
        artifact = build_deb(manifest, tmp_path / "dist")
    finally:
        os.umask(previous)

    assert artifact.is_file()
    fields = subprocess.run(
        ["dpkg-deb", "--field", str(artifact), "Package", "Version", "Architecture"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    assert fields == [
        "Package: pkgforgeexample",
        "Version: 1.0.0",
        "Architecture: all",
    ]
    contents = subprocess.run(
        ["dpkg-deb", "--contents", str(artifact)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert "./usr/share/doc/pkgforge-example/README.txt" in contents
