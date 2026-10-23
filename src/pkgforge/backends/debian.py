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
        raw_mappings = target.get("DEPENDENCY_MAP", [])
        if not isinstance(raw_mappings, list):
            raise GenerationError(
                "TARGETS.DEBIAN.DEPENDENCY_MAP must be an array of mapping objects"
            )

        mappings: dict[str, str] = {}
        for index, mapping in enumerate(raw_mappings):
            if not isinstance(mapping, dict):
                raise GenerationError(
                    f"TARGETS.DEBIAN.DEPENDENCY_MAP[{index}] must be an object"
                )
            dependency = mapping.get("DEPENDENCY")
            package_name = mapping.get("PACKAGE")
            if not isinstance(dependency, str) or not dependency.strip():
                raise GenerationError(
                    f"TARGETS.DEBIAN.DEPENDENCY_MAP[{index}].DEPENDENCY must be a non-empty string"
                )
            if dependency in mappings:
                raise GenerationError(
                    f"duplicate Debian dependency mapping for {dependency!r}"
                )
            if not isinstance(package_name, str) or not re.fullmatch(
                r"[a-z0-9][a-z0-9+.-]*", package_name
            ):
                raise GenerationError(
                    f"TARGETS.DEBIAN.DEPENDENCY_MAP[{index}].PACKAGE must be "
                    "a valid Debian package name"
                )
            mappings[dependency] = package_name

        missing = [dependency for dependency in deps if dependency not in mappings]
        if missing:
            raise GenerationError(
                "explicit Debian package mappings required for: " + ", ".join(missing)
            )
        mapped_deps = [mappings[dependency] for dependency in deps]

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

        depends_field = "Depends: " + chr(36) + "{misc:Depends}, " + chr(36) + "{shlibs:Depends}"
        content = (
            f"Source: {package}\nSection: {section}\nPriority: optional\n"
            f"Maintainer: {_debian_text(maintainer)}\nBuild-Depends: debhelper-compat (= 13)\n"
            f"Standards-Version: 4.7.0\n\nPackage: {package}\nArchitecture: {architecture}\n"
            f"Version: {_debian_text(version)}\n{depends_field}"
            + (", " + ", ".join(mapped_deps) if mapped_deps else "")
            + f"\nDescription: {_debian_text(description)}\n"
        )
        return [write_text(output_dir, "debian/control", content)]
