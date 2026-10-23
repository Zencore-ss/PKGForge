"""Debian packaging definition generator (does not build .deb files)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..errors import GenerationError
from .base import Backend, write_text


def _debian_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", " ").strip()


class DebianBackend(Backend):
    name = "debian"
    description = "Generate a Debian debian/control starter file"
    supported_platforms = ("linux",)
    generated_files = ("debian/control",)

    def generate(self, manifest: dict[str, Any], output_dir: Path) -> list[Path]:
        project = manifest["PROJECT"]
        package = re.sub(r"[^a-z0-9+.-]+", "-", project["NAME"].lower()).strip("-.")
        if not package or not package[0].isalnum():
            raise GenerationError("project name cannot be mapped to a valid Debian package name")

        version = project["VERSION"]
        if not re.fullmatch(r"[0-9][A-Za-z0-9.+:~ -]*", version):
            raise GenerationError(
                f"version {version!r} cannot be represented safely as a Debian version"
            )

        target = manifest["TARGETS"].get("DEBIAN", {})
        deps = manifest["DEPENDENCIES"].get("RUNTIME", [])
        mappings = target.get("DEPENDENCY_MAP", {})
        if not isinstance(mappings, dict):
            raise GenerationError("TARGETS.DEBIAN.DEPENDENCY_MAP must be an object")
        missing = [dep for dep in deps if dep not in mappings]
        if missing:
            raise GenerationError(
                "explicit Debian package mappings required for: " + ", ".join(missing)
            )

        mapped_deps = [mappings[dep] for dep in deps]
        valid_dependencies = all(
            isinstance(dep, str) and re.fullmatch(r"[a-z0-9][a-z0-9+.-]*", dep)
            for dep in mapped_deps
        )
        if not valid_dependencies:
            raise GenerationError("Debian dependency mappings must use valid package-name syntax")

        section = target.get("SECTION", "utils")
        if not isinstance(section, str) or not re.fullmatch(
            r"[a-z0-9][a-z0-9+/-]*", section
        ):
            raise GenerationError("TARGETS.DEBIAN.SECTION contains invalid characters")

        architecture = target.get("ARCHITECTURE", "all")
        if not isinstance(architecture, str) or not re.fullmatch(
            r"[a-z0-9][a-z0-9-]*", architecture
        ):
            raise GenerationError("TARGETS.DEBIAN.ARCHITECTURE contains invalid characters")

        maintainer = project.get("MAINTAINER", "Unknown Maintainer")
        description = project["DESCRIPTION"]
        if not isinstance(maintainer, str) or any(char in maintainer for char in "\r\n"):
            raise GenerationError("PROJECT.MAINTAINER must be a single-line string")
        if any(char in description for char in "\r\n"):
            raise GenerationError("PROJECT.DESCRIPTION must be a single-line string")

        content = (
            f"Source: {package}\nSection: {section}\nPriority: optional\n"
            f"Maintainer: {_debian_text(maintainer)}\nBuild-Depends: debhelper-compat (= 13)\n"
            f"Standards-Version: 4.7.0\n\nPackage: {package}\nArchitecture: {architecture}\n"
            f"Version: {_debian_text(version)}\nDepends: ${{misc:Depends}}, ${{shlibs:Depends}}"
            + (", " + ", ".join(mapped_deps) if mapped_deps else "")
            + f"\nDescription: {_debian_text(description)}\n"
        )
        return [write_text(output_dir, "debian/control", content)]
