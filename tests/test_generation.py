import json

import pytest

from pkgforge.backends import get_backends
from pkgforge.backends.base import write_text
from pkgforge.cli import EXAMPLE
from pkgforge.engine import generate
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
    assert written == [tmp_path / "PKGBUILD"]
    content = written[0].read_text(encoding="utf-8")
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
        lambda command: "/usr/bin/makepkg" if command == "makepkg" else None,
    )
    report = check_toolchains("arch")
    assert report["AVAILABLE"] is True
    assert report["BACKENDS"]["arch"]["TOOLS"]["makepkg"] == "/usr/bin/makepkg"

    missing = check_toolchains("debian")
    assert missing["AVAILABLE"] is False
    assert missing["BACKENDS"]["debian"]["TOOLS"]["dpkg-deb"] is None


def test_toolchain_diagnostics_reject_unknown_backend():
    from pkgforge.engine import check_toolchains

    with pytest.raises(GenerationError, match="no native toolchain"):
        check_toolchains("unknown")
