"""RPM spec-file starter generator; does not invoke rpmbuild."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..errors import GenerationError
from .base import Backend, write_text


class RPMBackend(Backend):
    name = "rpm"
    description = "Generate a reviewable RPM spec-file starter"
    supported_platforms = ("linux",)
    generated_files = ("packaging/pkgforge.spec",)

    def generate(self, manifest: dict[str, Any], output_dir: Path) -> list[Path]:
        project = manifest["PROJECT"]
        name = re.sub(r"[^A-Za-z0-9.+_-]+", "-", project["NAME"]).strip("-._+")
        version = project["VERSION"]
        if not name or not re.fullmatch(r"[A-Za-z0-9.+_~-]+", version):
            raise GenerationError(\n                "project NAME or VERSION cannot be represented safely in an RPM spec"\n            )
        description = project["DESCRIPTION"]
        if any(c in description for c in "\r\n"):
            raise GenerationError("PROJECT.DESCRIPTION must be a single-line string")
        target = manifest["TARGETS"].get("RPM", {})
        release = target.get("RELEASE", "1")
        if not isinstance(release, str) or not re.fullmatch(r"[A-Za-z0-9._]+", release):
            raise GenerationError(\n                "TARGETS.RPM.RELEASE must contain only letters, numbers, dot, and underscore"\n            )
        url = project.get("HOMEPAGE", "")
        if not isinstance(url, str) or any(c in url for c in "\r\n"):
            raise GenerationError("PROJECT.HOMEPAGE must be a single-line string")
        license_name = project["LICENSE"]
        if any(c in license_name for c in "\r\n%"):
            raise GenerationError("PROJECT.LICENSE contains unsupported RPM spec characters")
        content = (
            f"Name: {name}\nVersion: {version}\nRelease: {release}%{{?dist}}\n"
            f"Summary: {description}\nLicense: {license_name}\nURL: {url}\n"
            "BuildArch: noarch\n\n"
            "%description\n" + description + "\n\n"
            "%prep\n# TODO: prepare source tree\n\n"
            "%build\n# TODO: build application using the project's build system\n\n"
            "%install\n# TODO: install application files beneath %{buildroot}\n\n"
            "%files\n# TODO: enumerate installed files explicitly\n\n"
            "%changelog\n# TODO: add dated changelog entries\n"
        )
        return [write_text(output_dir, "packaging/pkgforge.spec", content)]
