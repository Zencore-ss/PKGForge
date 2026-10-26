import json
import shutil
import subprocess
from pathlib import Path

import pytest

from pkgforge.engine import build_deb


@pytest.mark.skipif(shutil.which("dpkg-deb") is None, reason="dpkg-deb is unavailable")
def test_debian_profile_builds_and_inspects_real_deb(tmp_path):
    project = tmp_path / "project"
    payload = project / "payload" / "bin"
    payload.mkdir(parents=True)
    executable = payload / "example"
    executable.write_text("#!/bin/sh\necho pkgforge\n", encoding="utf-8")
    executable.chmod(0o755)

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
                    {"SOURCE": "bin/example", "DESTINATION": "bin/example"}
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
