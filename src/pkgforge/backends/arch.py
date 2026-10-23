"""Arch Linux PKGBUILD starter generator. It does not run makepkg."""

from __future__ import annotations

import re
import shlex
from pathlib import Path
from typing import Any

from ..errors import GenerationError
from .base import Backend, write_text


class ArchBackend(Backend):
    name = "arch"
    description = "Generate a PKGBUILD starter file"
    supported_platforms = ("linux",)
    generated_files = ("PKGBUILD",)

    def generate(self, manifest: dict[str, Any], output_dir: Path) -> list[Path]:
        project = manifest["PROJECT"]
        pkgname = re.sub(r"[^a-z0-9@._+-]+", "-", project["NAME"].lower()).strip("-")
        if not pkgname:
            raise GenerationError("project name cannot be mapped to a valid Arch package name")

        version = project["VERSION"]
        if not re.fullmatch(r"[A-Za-z0-9.+_:-]+", version):
            raise GenerationError(f"version {version!r} contains unsafe PKGBUILD characters")

        target = manifest["TARGETS"].get("ARCH", {})
        sources = target.get("SOURCES", [])
        if not isinstance(sources, list) or not all(isinstance(source, str) for source in sources):
            raise GenerationError("TARGETS.ARCH.SOURCES must be an array of strings")

        depends = target.get("DEPENDS", [])
        makedepends = target.get("MAKEDEPENDS", [])
        for key, values in (("DEPENDS", depends), ("MAKEDEPENDS", makedepends)):
            valid_values = isinstance(values, list) and all(
                isinstance(value, str) and value for value in values
            )
            if not valid_values:
                raise GenerationError(
                    f"TARGETS.ARCH.{key} must be an array of non-empty strings"
                )
            if not all(
                re.fullmatch(r"[A-Za-z0-9@._+:-]+", value) for value in values
            ):
                raise GenerationError(
                    f"TARGETS.ARCH.{key} contains unsafe package-name characters"
                )

        build_commands = target.get("BUILD_COMMANDS", [])
        package_commands = target.get("PACKAGE_COMMANDS", [])
        command_groups = (
            ("BUILD_COMMANDS", build_commands),
            ("PACKAGE_COMMANDS", package_commands),
        )
        for key, values in command_groups:
            if not isinstance(values, list) or not all(
                isinstance(value, str) and value.strip() for value in values
            ):
                raise GenerationError(
                    f"TARGETS.ARCH.{key} must be an array of non-empty strings"
                )
            if any("\\n" in value or "\\r" in value for value in values):
                raise GenerationError(f"TARGETS.ARCH.{key} may not contain newlines")

        architecture = target.get("ARCHITECTURE", "any")
        if not isinstance(architecture, str) or not re.fullmatch(
            r"[A-Za-z0-9_]+", architecture
        ):
            raise GenerationError("TARGETS.ARCH.ARCHITECTURE contains invalid characters")

        lines = [
            f"pkgname={shlex.quote(pkgname)}",
            f"pkgver={shlex.quote(version.replace('-', '_'))}",
            "pkgrel=1",
            f"pkgdesc={shlex.quote(project['DESCRIPTION'])}",
            f"arch=({shlex.quote(architecture)})",
            f"url={shlex.quote(project.get('HOMEPAGE', ''))}",
            f"license=({shlex.quote(project['LICENSE'])})",
            f"depends=({' '.join(shlex.quote(value) for value in depends)})",
            f"makedepends=({' '.join(shlex.quote(value) for value in makedepends)})",
            f"source=({' '.join(shlex.quote(value) for value in sources)})",
            "sha256sums=('SKIP')",
            "",
            "build() {",
            *[f"  {command}" for command in build_commands],
            "}",
            "",
            "package() {",
            *[f"  {command}" for command in package_commands],
            "}",
            "",
        ]
        return [write_text(output_dir, "PKGBUILD", "\\n".join(lines))]
