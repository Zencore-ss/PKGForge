"""AppImage packaging scaffold generator; no AppImage is built."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..errors import GenerationError
from .base import Backend, write_text


class AppImageBackend(Backend):
    name = "appimage"
    description = "Generate an AppDir scaffold and starter AppRun"
    supported_platforms = ("linux",)
    generated_files = ("AppDir/AppRun", "AppDir/README.txt")

    def generate(self, manifest: dict[str, Any], output_dir: Path) -> list[Path]:
        project = manifest["PROJECT"]
        executable = manifest["BUILD"].get("ENTRY_POINT")
        if not isinstance(executable, str) or not executable.strip():
            raise GenerationError("BUILD.ENTRY_POINT is required for AppImage scaffolding")
        if not re.fullmatch(r"[A-Za-z0-9._+-]+", executable):
            raise GenerationError("BUILD.ENTRY_POINT contains unsafe path characters")
        apprun = (
            "#!/bin/sh\nset -eu\n"
            'HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"\n'
            f'exec "$HERE/usr/bin/{executable}" "$@"\n'
        )
        readme = (
            f"AppDir scaffold for {project['NAME']}\n\n"
            "This is a starter scaffold, not a complete or validated AppImage.\n"
            "Install the application into AppDir/usr/bin and add required resources.\n"
            "Review AppRun, permissions, runtime dependencies, and desktop integration.\n"
            "Use linuxdeploy/appimagetool only in a controlled build environment.\n"
        )
        app_run_path = write_text(output_dir, "AppDir/AppRun", apprun)
        readme_path = write_text(output_dir, "AppDir/README.txt", readme)
        return [app_run_path, readme_path]
