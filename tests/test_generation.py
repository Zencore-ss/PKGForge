import json
from pathlib import Path

import pytest

from pkgforge.backends import get_backends
from pkgforge.backends.base import write_text
from pkgforge.cli import EXAMPLE
from pkgforge.engine import build_deb, check_toolchains, generate
from pkgforge.errors import GenerationError
from pkgforge.manifest import validate_manifest_data


def manifest():
    return validate_manifest_data(json.loads(json.dumps(EXAMPLE)))


def test_backend_registry():
    assert set(get_backends()) == {"debian", "arch", "appimage", "rpm"}


def test_debian_requires_explicit_dependency_mapping(tmp_path):
    data = manifest()
    data["DEPENDENCIES"]["RUNTIME"] = ["pyside6"]
    with pytest.raises(GenerationError, match="explicit Debian package mappings"):
        generate(data, "debian", tmp_path)


def test_debian_generates_control_file(tmp_path):
    written = generate(manifest(), "debian", tmp_path)
    control = tmp_path / "debian" / "control"
    assert control in written
    assert "Package: exampleapp" in control.read_text(encoding="utf-8")


def test_arch_generates_valid_line_separated_pkgbuild(tmp_path):
    written = generate(manifest(), "arch", tmp_path)
    assert written == [tmp_path / "PKGBUILD", tmp_path / "PACKAGE-NOTES.md"]
    content = (tmp_path / "PKGBUILD").read_text(encoding="utf-8")
    assert (tmp_path / "PACKAGE-NOTES.md").is_file()
    assert "pkgname=exampleapp\npkgver=1.0.0\n" in content
    assert "build() {\n" in content
    assert "\\n" not in content


def test_arch_rejects_actual_newlines_in_commands(tmp_path):
    data = manifest()
    data["TARGETS"]["ARCH"]["BUILD_COMMANDS"] = ["echo safe\necho injected"]
    with pytest.raises(GenerationError, match="may not contain newlines"):
        generate(data, "arch", tmp_path)


def test_appimage_requires_entrypoint(tmp_path):
    data = manifest()
    data["BUILD"].pop("ENTRY_POINT")
    with pytest.raises(GenerationError, match="ENTRY_POINT"):
        generate(data, "appimage", tmp_path)


def test_appimage_generates_scaffold(tmp_path):
    written = generate(manifest(), "appimage", tmp_path)
    assert len(written) == 2
    assert (tmp_path / "AppDir" / "AppRun").exists()


def test_rpm_generates_spec_scaffold(tmp_path):
    written = generate(manifest(), "rpm", tmp_path)
    assert written == [tmp_path / "packaging" / "pkgforge.spec"]
    content = written[0].read_text(encoding="utf-8")
    assert "Name: ExampleApp" in content
    assert "%files" in content


def test_no_overwrite(tmp_path):
    destination = tmp_path / "PKGBUILD"
    destination.write_text("keep this", encoding="utf-8")
    with pytest.raises(GenerationError, match="refusing to overwrite"):
        generate(manifest(), "arch", tmp_path)
    assert destination.read_text(encoding="utf-8") == "keep this"


def test_path_escape_rejected(tmp_path):
    with pytest.raises(GenerationError, match="unsafe generated relative path"):
        write_text(tmp_path, "../escape.txt", "nope")


def test_unknown_backend(tmp_path):
    with pytest.raises(GenerationError, match="unknown backend"):
        generate(manifest(), "not-real", tmp_path)


def test_debian_dependency_mapping_uses_uppercase_key_records(tmp_path):
    data = manifest()
    data["DEPENDENCIES"]["RUNTIME"] = ["pyside6"]
    data["TARGETS"]["DEBIAN"]["DEPENDENCY_MAP"] = [
        {"DEPENDENCY": "pyside6", "PACKAGE": "python3-pyside6"}
    ]
    data = validate_manifest_data(data)
    written = generate(data, "debian", tmp_path)
    control = written[0].read_text(encoding="utf-8")
    assert "python3-pyside6" in control


def test_entry_point_backend_plugin_is_discovered(monkeypatch):
    import pkgforge.backends as backend_registry
    from pkgforge.backends.base import Backend

    class SamplePlugin(Backend):
        name = "sample-plugin"
        description = "Test plugin backend"
        supported_platforms = ("test",)
        generated_files = ("sample.txt",)

        def generate(self, manifest, output_dir):
            return []

    class FakeEntryPoint:
        name = "sample-plugin"

        def load(self):
            return SamplePlugin

    monkeypatch.setattr(
        backend_registry,
        "entry_points",
        lambda **kwargs: [FakeEntryPoint()],
    )
    assert "sample-plugin" in backend_registry.get_backends()


def test_backend_plugin_cannot_shadow_builtin(monkeypatch):
    import pkgforge.backends as backend_registry
    from pkgforge.errors import PkgForgeError

    class FakeEntryPoint:
        name = "arch"

        def load(self):
            raise AssertionError("conflicting entry point must be rejected before import")

    monkeypatch.setattr(
        backend_registry,
        "entry_points",
        lambda **kwargs: [FakeEntryPoint()],
    )
    with pytest.raises(PkgForgeError, match="conflicts with a built-in"):
        backend_registry.get_backends()



def test_toolchain_diagnostics_report_missing_tools(monkeypatch):
    from pkgforge.engine import check_toolchains

    monkeypatch.setattr(
        "pkgforge.engine.shutil.which",
        lambda command: (
            f"/usr/bin/{command}"
            if command in {"makepkg", "pacman", "bsdtar"}
            else None
        ),
    )
    report = check_toolchains("arch")
    assert report["AVAILABLE"] is True
    tools = report["BACKENDS"]["arch"]["TOOLS"]
    assert tools["makepkg"] == "/usr/bin/makepkg"
    assert tools["pacman"] == "/usr/bin/pacman"
    assert tools["bsdtar"] == "/usr/bin/bsdtar"

    missing = check_toolchains("debian")
    assert missing["AVAILABLE"] is False
    assert missing["BACKENDS"]["debian"]["TOOLS"]["dpkg-deb"] is None


def test_toolchain_diagnostics_reject_unknown_backend():
    from pkgforge.engine import check_toolchains

    with pytest.raises(GenerationError, match="no native toolchain"):
        check_toolchains("unknown")



def test_termux_backend_generates_native_tool_manifest(tmp_path):
    data = manifest()
    target = data["TARGETS"]["DEBIAN"]
    target["PROFILE"] = "termux"
    target["ARCHITECTURE"] = "aarch64"
    target["DATA_FILES"] = [
        {"SOURCE": "bin/example", "DESTINATION": "bin/example"}
    ]
    data = validate_manifest_data(data)

    written = generate(data, "debian", tmp_path)
    control = (tmp_path / "debian" / "control").read_text(encoding="utf-8")
    tool_manifest = json.loads(
        (tmp_path / "debian" / "termux-create-package.json").read_text(encoding="utf-8")
    )
    assert written[0] == tmp_path / "debian" / "control"
    assert "Architecture: aarch64\n" in control
    assert tool_manifest["installation_prefix"] == "/data/data/com.termux/files/usr"
    assert tool_manifest["control"]["Package"] == "exampleapp"
    assert tool_manifest["data_files"]["bin/example"]["source"] == "bin/example"


def test_termux_backend_rejects_unsafe_payload_destination(tmp_path):
    data = manifest()
    data["TARGETS"]["DEBIAN"]["PROFILE"] = "termux"
    data["TARGETS"]["DEBIAN"]["DATA_FILES"] = [
        {"SOURCE": "example", "DESTINATION": "../outside"}
    ]
    with pytest.raises(GenerationError, match="safe relative path"):
        generate(validate_manifest_data(data), "debian", tmp_path)


def test_termux_doctor_checks_termux_builder_and_dpkg(monkeypatch):
    monkeypatch.setattr(
        "pkgforge.engine.shutil.which",
        lambda command: f"/usr/bin/{command}" if command == "dpkg-deb" else None,
    )
    report = check_toolchains("debian", "termux")
    assert report["AVAILABLE"] is False
    tools = report["BACKENDS"]["debian:termux"]["TOOLS"]
    assert tools["termux-create-package"] is None
    assert tools["dpkg-deb"] == "/usr/bin/dpkg-deb"


def test_build_deb_uses_native_builder_and_validates_artifact(
    tmp_path, monkeypatch
):
    import subprocess
    from types import SimpleNamespace

    project = tmp_path / "project"
    payload = project / "payload" / "bin"
    payload.mkdir(parents=True)
    (payload / "example").write_text("#!/usr/bin/env python\\n", encoding="utf-8")
    data = manifest()
    data["TARGETS"]["DEBIAN"]["PROFILE"] = "termux"
    data["TARGETS"]["DEBIAN"]["ARCHITECTURE"] = "all"
    data["TARGETS"]["DEBIAN"]["FILES_DIR"] = "payload"
    data["TARGETS"]["DEBIAN"]["DATA_FILES"] = [
        {"SOURCE": "bin/example", "DESTINATION": "bin/example"}
    ]
    manifest_path = project / "pkgforge.json"
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(
        "pkgforge.engine.shutil.which",
        lambda command: f"/usr/bin/{command}",
    )
    calls = []

    def fake_run(args, **kwargs):
        calls.append(args)
        if args[0] == "/usr/bin/termux-create-package":
            config = json.loads(Path(args[1]).read_text(encoding="utf-8"))
            artifact = Path(config["deb_dir"]) / config["deb_name"]
            artifact.write_bytes(b"fake-deb")
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        if args[1] == "--contents":
            return SimpleNamespace(
                returncode=0,
                stdout="./data/data/com.termux/files/usr/bin/example\n",
                stderr="",
            )
        if args[1] == "--field":
            return SimpleNamespace(
                returncode=0,
                stdout="Package: exampleapp\nVersion: 1.0.0\nArchitecture: all\n",
                stderr="",
            )
        return SimpleNamespace(returncode=0, stdout="package info\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    artifact = build_deb(manifest_path, tmp_path / "dist")
    assert artifact.is_file()
    assert calls[0][0] == "/usr/bin/termux-create-package"
    assert calls[1][0] == "/usr/bin/dpkg-deb"
    assert calls[1][1] == "--info"
    assert calls[2][1] == "--contents"
    assert calls[3][1] == "--field"


def test_build_deb_rejects_missing_payload(tmp_path):
    data = manifest()
    data["TARGETS"]["DEBIAN"]["PROFILE"] = "termux"
    data["TARGETS"]["DEBIAN"]["DATA_FILES"] = [
        {"SOURCE": "missing", "DESTINATION": "bin/missing"}
    ]
    path = tmp_path / "pkgforge.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(GenerationError, match="does not exist"):
        build_deb(path, tmp_path / "dist")



def test_debian_profile_uses_standard_linux_prefix(tmp_path):
    data = manifest()
    data["TARGETS"]["DEBIAN"]["PROFILE"] = "debian"
    data["TARGETS"]["DEBIAN"]["DATA_FILES"] = [
        {"SOURCE": "usr/bin/example", "DESTINATION": "bin/example"}
    ]
    written = generate(validate_manifest_data(data), "debian", tmp_path)
    config = json.loads(
        (tmp_path / "debian" / "termux-create-package.json").read_text(encoding="utf-8")
    )
    assert len(written) == 2
    assert config["installation_prefix"] == "/usr"
    assert config["data_files"]["bin/example"]["source"] == "usr/bin/example"
