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


def test_payload_rejects_symlink_escaping_files_root(tmp_path):
    from pkgforge.engine import _copy_payload

    files_root = tmp_path / "files"
    files_root.mkdir()
    outside = tmp_path / "outside-secret"
    outside.write_text("not package data", encoding="utf-8")
    (files_root / "escape").symlink_to(outside)

    with pytest.raises(GenerationError, match="symlink escapes FILES_DIR"):
        _copy_payload(
            files_root,
            tmp_path / "stage",
            "/usr",
            [{"SOURCE": ".", "DESTINATION": "share/example"}],
        )


def test_payload_excludes_output_directory_from_directory_copy(tmp_path):
    from pkgforge.engine import _copy_payload

    files_root = tmp_path / "project"
    (files_root / "src").mkdir(parents=True)
    (files_root / "src" / "app.py").write_text("print('ok')", encoding="utf-8")
    (files_root / "dist").mkdir()
    (files_root / "dist" / "previous.deb").write_bytes(b"old artifact")
    staging = tmp_path / "stage"
    staging.mkdir()

    _copy_payload(
        files_root,
        staging,
        "/usr",
        [{"SOURCE": ".", "DESTINATION": "share/example", "FIX_PERMISSIONS": False}],
        excluded_path=files_root / "dist",
    )

    copied = staging / "usr" / "share" / "example"
    assert (copied / "src" / "app.py").is_file()
    assert not (copied / "dist").exists()


def test_payload_permission_fix_normalizes_modes(tmp_path):
    from pkgforge.engine import _copy_payload

    files_root = tmp_path / "files"
    files_root.mkdir()
    executable = files_root / "run"
    executable.write_text("#!/bin/sh\\n", encoding="utf-8")
    executable.chmod(0o777)
    regular = files_root / "data"
    regular.write_text("data", encoding="utf-8")
    regular.chmod(0o600)
    staging = tmp_path / "stage"
    staging.mkdir()

    _copy_payload(
        files_root,
        staging,
        "/usr",
        [{"SOURCE": "run", "DESTINATION": "bin/run"}],
    )
    _copy_payload(
        files_root,
        staging,
        "/usr",
        [{"SOURCE": "data", "DESTINATION": "share/data"}],
    )

    assert (staging / "usr" / "bin" / "run").stat().st_mode & 0o777 == 0o755
    assert (staging / "usr" / "share" / "data").stat().st_mode & 0o777 == 0o644


def test_debian_control_files_are_preserved(tmp_path):
    from pkgforge.engine import _copy_debian_control_files

    files_root = tmp_path / "files"
    files_root.mkdir()
    script = files_root / "postinst"
    script.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")
    script.chmod(0o755)
    conffiles = files_root / "conffiles"
    conffiles.write_text("/etc/example.conf\\n", encoding="utf-8")
    control_dir = tmp_path / "stage" / "DEBIAN"
    control_dir.mkdir(parents=True)

    _copy_debian_control_files(files_root, control_dir)

    assert (control_dir / "postinst").read_text(encoding="utf-8") == (
        script.read_text(encoding="utf-8")
    )
    assert (control_dir / "postinst").stat().st_mode & 0o777 == 0o755
    assert (control_dir / "conffiles").is_file()


def test_debian_control_files_reject_symlinks(tmp_path):
    from pkgforge.engine import _copy_debian_control_files

    files_root = tmp_path / "files"
    files_root.mkdir()
    outside = tmp_path / "outside"
    outside.write_text("unsafe", encoding="utf-8")
    (files_root / "postinst").symlink_to(outside)
    control_dir = tmp_path / "control"
    control_dir.mkdir()

    with pytest.raises(GenerationError, match="must be a regular file"):
        _copy_debian_control_files(files_root, control_dir)



def test_arch_generator_emits_native_metadata_and_lifecycle_hooks(tmp_path):
    from pkgforge.backends.arch import ArchBackend

    data = json.loads(json.dumps(EXAMPLE))
    data["TARGETS"]["ARCH"].update(
        {
            "PACKAGE_NAME": "exampleapp",
            "RELEASE": "2",
            "DEPENDS": ["python"],
            "MAKEDEPENDS": ["python-build"],
            "OPTDEPENDS": ["git: optional integration"],
            "BACKUP": ["etc/exampleapp.conf"],
            "DATA_FILES": [
                {"SOURCE": "bin/example", "DESTINATION": "usr/bin/example"}
            ],
            "INSTALL_HOOKS": {
                "POST_INSTALL": ["systemctl daemon-reload"],
                "PRE_REMOVE": ["systemctl stop exampleapp.service || true"],
            },
            "ALPM_HOOKS": [
                {
                    "NAME": "exampleapp-cache",
                    "DESCRIPTION": "Refresh the example application cache",
                    "WHEN": "PostTransaction",
                    "OPERATION": ["Install", "Upgrade"],
                    "TYPE": "Path",
                    "TARGET": ["usr/share/exampleapp/*"],
                    "EXEC": "/usr/bin/exampleapp-cache-refresh",
                    "NEEDS_TARGET": True,
                }
            ],
        }
    )
    written = ArchBackend().generate(data, tmp_path)
    paths = {path.name for path in written}
    assert paths == {"PKGBUILD", "exampleapp.install", "PACKAGE-NOTES.md", "exampleapp-cache.hook"}

    pkgbuild = (tmp_path / "PKGBUILD").read_text(encoding="utf-8")
    assert "pkgrel=2" in pkgbuild
    assert "backup=(etc/exampleapp.conf)" in pkgbuild
    assert "install=exampleapp.install" in pkgbuild
    assert '"$startdir/payload"/' in pkgbuild
    assert "cp -a" in pkgbuild
    assert "pacman -U" not in pkgbuild
    assert "usr/share/libalpm/hooks/exampleapp-cache.hook" in pkgbuild

    install_script = (tmp_path / "exampleapp.install").read_text(encoding="utf-8")
    assert "post_install()" in install_script
    assert "pre_remove()" in install_script
    assert "systemctl daemon-reload" in install_script
    assert "systemctl stop exampleapp.service || true" in install_script
    alpm_hook = (tmp_path / "hooks" / "exampleapp-cache.hook").read_text(encoding="utf-8")
    assert "When = PostTransaction" in alpm_hook
    assert "Operation = Install" in alpm_hook
    assert "NeedsTargets" in alpm_hook


def test_arch_generator_rejects_unsafe_hook_commands(tmp_path):
    from pkgforge.backends.arch import ArchBackend

    data = json.loads(json.dumps(EXAMPLE))
    data["TARGETS"]["ARCH"]["INSTALL_HOOKS"] = {
        "POST_INSTALL": ["echo unsafe\nrm -rf /"]
    }
    with pytest.raises(GenerationError, match="may not contain newlines"):
        ArchBackend().generate(data, tmp_path)


def test_arch_build_runs_makepkg_and_inspects_without_installing(tmp_path, monkeypatch):
    from pkgforge.engine import build_arch

    files_root = tmp_path / "payload"
    (files_root / "share").mkdir(parents=True)
    (files_root / "share" / "readme.txt").write_text("package payload", encoding="utf-8")
    (files_root / "__pycache__").mkdir()
    (files_root / "__pycache__" / "bad.pyc").write_bytes(b"cache")

    data = json.loads(json.dumps(EXAMPLE))
    data["TARGETS"]["ARCH"].update(
        {
            "PACKAGE_NAME": "exampleapp",
            "FILES_DIR": "payload",
            "DATA_FILES": [
                {"SOURCE": ".", "DESTINATION": "usr/share/exampleapp"}
            ],
        }
    )
    manifest = tmp_path / "pkgforge.json"
    manifest.write_text(json.dumps(data), encoding="utf-8")

    commands = []

    def fake_which(command):
        return f"/usr/bin/{command}"

    def fake_run(command, *, cwd, timeout, operation, env=None):
        commands.append(command)
        if command[0].endswith("makepkg") and "--printsrcinfo" in command:
            return SimpleNamespace(returncode=0, stdout="pkgbase = exampleapp\n", stderr="")
        if command[0].endswith("makepkg"):
            staged = cwd / "payload"
            assert (staged / "share" / "readme.txt").is_file()
            assert not (staged / "__pycache__").exists()
            artifact = cwd / "exampleapp-1.0.0-1-any.pkg.tar.zst"
            artifact.write_bytes(b"fake Arch package")
            return SimpleNamespace(returncode=0, stdout="built", stderr="")
        if command[0].endswith("pacman") and "-Qip" in command:
            return SimpleNamespace(
                returncode=0,
                stdout=(
                    "Name            : exampleapp\n"
                    "Version         : 1.0.0-1\n"
                    "Architecture    : any\n"
                ),
                stderr="",
            )
        if command[0].endswith("pacman") and "-Qlp" in command:
            return SimpleNamespace(
                returncode=0,
                stdout="exampleapp usr/share/exampleapp/readme.txt\n",
                stderr="",
            )
        if command[0].endswith("bsdtar"):
            return SimpleNamespace(
                returncode=0,
                stdout=".PKGINFO\nusr/share/exampleapp/readme.txt\n",
                stderr="",
            )
        raise AssertionError(f"unexpected command: {command}")

    monkeypatch.setattr("pkgforge.engine.shutil.which", fake_which)
    monkeypatch.setattr("pkgforge.engine.os.geteuid", lambda: 1000)
    monkeypatch.setattr("pkgforge.engine._run", fake_run)

    artifact = build_arch(manifest, tmp_path / "dist")

    assert artifact.is_file()
    assert artifact.name == "exampleapp-1.0.0-1-any.pkg.tar.zst"
    assert any("--printsrcinfo" in command for command in commands)
    build_command = next(command for command in commands if "--cleanbuild" in command)
    assert "--nodeps" in build_command
    assert "--syncdeps" not in build_command
    assert not any("-U" in command for command in commands)
