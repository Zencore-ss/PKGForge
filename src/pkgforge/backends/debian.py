"""Debian-family package manifest generator.

Termux packages use the termux-create-package utility and a Termux installation
prefix. Conventional Debian packages use the same metadata model but a different
native build path, which is implemented separately.
"""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

from ..errors import GenerationError
from .base import Backend, write_text

TERMUX_PREFIX = "/data/data/com.termux/files/usr"
DEBIAN_PREFIX = "/usr"
TERMUX_ARCHITECTURES = {"all", "arm", "i686", "aarch64", "x86_64"}


def _valid_package_name(value: str) -> bool:
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9+.-]+", value))


def _validate_relative_destination(value: str, index: int) -> str:
    path = PurePosixPath(value)
    if (
        not value
        or not path.parts
        or path.is_absolute()
        or any(part in {"", ".", ".."} for part in path.parts)
        or "\\" in value
        or "\n" in value
        or "\r" in value
    ):
        raise GenerationError(
            f"TARGETS.DEBIAN.DATA_FILES[{index}].DESTINATION must be a safe "
            "relative path below the installation prefix"
        )
    return path.as_posix()


class DebianBackend(Backend):
    name = "debian"
    description = "Generate Debian or Termux .deb package metadata"
    supported_platforms = ("linux", "android-termux")
    generated_files = (
        "debian/control",
        "debian/termux-create-package.json",
        "debian/requirements.txt",
        "debian/launcher",
    )

    def generate(self, manifest: dict[str, Any], output_dir: Path) -> list[Path]:
        project = manifest["PROJECT"]
        target = manifest["TARGETS"].get("DEBIAN", {})
        profile = target.get("PROFILE", "debian")
        if profile not in {"debian", "termux"}:
            raise GenerationError("TARGETS.DEBIAN.PROFILE must be 'debian' or 'termux'")

        package = target.get("PACKAGE_NAME")
        if package is None:
            package = re.sub(
                r"[^a-z0-9+.-]+", "-", project["NAME"].lower()
            ).strip("-+.")
        if not isinstance(package, str) or not _valid_package_name(package):
            raise GenerationError(
                "TARGETS.DEBIAN.PACKAGE_NAME must be a valid Debian package name "
                "with at least two characters"
            )

        version = project["VERSION"]
        if not re.fullmatch(r"(?:[0-9]+:)?[0-9][A-Za-z0-9.+~]*(?:-[A-Za-z0-9.+~]+)?", version):
            raise GenerationError(
                f"version {version!r} cannot be represented safely as a Debian version"
            )

        architecture = target.get("ARCHITECTURE", "all")
        if not isinstance(architecture, str) or not re.fullmatch(
            r"[a-z0-9][a-z0-9-]*", architecture
        ):
            raise GenerationError("TARGETS.DEBIAN.ARCHITECTURE contains invalid characters")
        if profile == "termux" and architecture not in TERMUX_ARCHITECTURES:
            raise GenerationError(
                "Termux architecture must be one of: "
                + ", ".join(sorted(TERMUX_ARCHITECTURES))
            )

        prefix = target.get(
            "INSTALLATION_PREFIX",
            TERMUX_PREFIX if profile == "termux" else DEBIAN_PREFIX,
        )
        if not isinstance(prefix, str) or not prefix.startswith("/") or prefix.endswith("/"):
            raise GenerationError(
                "TARGETS.DEBIAN.INSTALLATION_PREFIX must be an absolute path "
                "without a trailing slash"
            )
        if ".." in PurePosixPath(prefix).parts:
            raise GenerationError("installation prefix cannot contain parent traversal")
        if profile == "termux" and prefix != TERMUX_PREFIX:
            raise GenerationError(
                f"Termux packages must use installation prefix {TERMUX_PREFIX!r}"
            )

        section = target.get("SECTION", "utils")
        if not isinstance(section, str) or not re.fullmatch(
            r"[a-z0-9][a-z0-9+/-]*", section
        ):
            raise GenerationError("TARGETS.DEBIAN.SECTION contains invalid characters")
        priority = target.get("PRIORITY", "optional")
        if not isinstance(priority, str) or priority not in {
            "required", "important", "standard", "optional", "extra"
        }:
            raise GenerationError("TARGETS.DEBIAN.PRIORITY is not a recognized Debian priority")

        maintainer = project.get("MAINTAINER", "Unknown Maintainer")
        description = project["DESCRIPTION"]
        homepage = project.get("HOMEPAGE", "")
        if not isinstance(maintainer, str) or any(char in maintainer for char in "\r\n"):
            raise GenerationError("PROJECT.MAINTAINER must be a single-line string")
        if not isinstance(description, str) or any(
            char in description for char in "\r\n"
        ):
            raise GenerationError("PROJECT.DESCRIPTION must be a single-line string")
        if not isinstance(homepage, str) or any(char in homepage for char in "\r\n"):
            raise GenerationError("PROJECT.HOMEPAGE must be a single-line string")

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
                    f"TARGETS.DEBIAN.DEPENDENCY_MAP[{index}].DEPENDENCY must be non-empty"
                )
            if dependency in mappings:
                raise GenerationError(
                    f"duplicate Debian dependency mapping for {dependency!r}"
                )
            if not isinstance(package_name, str) or not _valid_package_name(package_name):
                raise GenerationError(
                    f"TARGETS.DEBIAN.DEPENDENCY_MAP[{index}].PACKAGE must be a valid package name"
                )
            mappings[dependency] = package_name

        runtime_dependencies = manifest["DEPENDENCIES"].get("RUNTIME", [])
        pip_deps = target.get("PIP_DEPENDENCIES", [])
        missing = [
            name for name in runtime_dependencies if name not in mappings and name not in pip_deps
        ]
        if missing:
            raise GenerationError(
                "explicit Debian package mappings required for: " + ", ".join(missing)
                + ". Set DEPENDENCY_MAP or PIP_DEPENDENCIES, or retry with --interactive."
            )
        mapped_dependencies = [mappings[n] for n in runtime_dependencies if n in mappings]
        for native in target.get("DEPENDS", []):
            if not _valid_package_name(native):
                raise GenerationError(f"invalid native dependency: {native!r}")
            mapped_dependencies.append(native)
        entry = target.get("PYTHON_ENTRY_POINT")
        if pip_deps or entry:
            mapped_dependencies.append("python" if profile == "termux" else "python3")
        mapped_dependencies = list(dict.fromkeys(mapped_dependencies))

        files_dir = target.get("FILES_DIR", ".")
        if not isinstance(files_dir, str) or not files_dir.strip():
            raise GenerationError("TARGETS.DEBIAN.FILES_DIR must be a non-empty path")

        data_files: dict[str, dict[str, Any]] = {}
        aliases: set[str] = set()
        raw_files = target.get("DATA_FILES", [])
        if not isinstance(raw_files, list):
            raise GenerationError("TARGETS.DEBIAN.DATA_FILES must be an array")
        for index, item in enumerate(raw_files):
            if not isinstance(item, dict):
                raise GenerationError(f"TARGETS.DEBIAN.DATA_FILES[{index}] must be an object")
            source = item.get("SOURCE")
            destination = item.get("DESTINATION")
            if not isinstance(source, str) or not source.strip():
                raise GenerationError(
                    f"TARGETS.DEBIAN.DATA_FILES[{index}].SOURCE must be a non-empty path"
                )
            if Path(source).is_absolute() or ".." in Path(source).parts:
                raise GenerationError(
                    f"TARGETS.DEBIAN.DATA_FILES[{index}].SOURCE must stay inside FILES_DIR"
                )
            if not isinstance(destination, str) or not destination.strip():
                raise GenerationError(
                    f"TARGETS.DEBIAN.DATA_FILES[{index}].DESTINATION must be a non-empty path"
                )
            destination = _validate_relative_destination(destination, index)
            if destination in data_files:
                raise GenerationError(f"duplicate package destination: {destination}")
            file_record: dict[str, Any] = {"source": source}
            if item.get("RECURSIVE"):
                file_record["source_recurse"] = True
            if "FIX_PERMISSIONS" in item:
                file_record["fix_perm"] = item["FIX_PERMISSIONS"]
            if item.get("EXECUTABLE"):
                file_record["perm"] = "755"
            if item.get("COMMAND_ALIASES"):
                links = []
                for name in item["COMMAND_ALIASES"]:
                    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.+-]*", name):
                        raise GenerationError("invalid command alias")
                    link = f"bin/{name}"
                    if link in aliases:
                        raise GenerationError(f"duplicate command alias: {link}")
                    aliases.add(link)
                    links.append(link)
                file_record["symlink_destinations"] = links
            data_files[destination] = file_record

        if aliases.intersection(data_files) or (aliases and "bin" in data_files):
            raise GenerationError("command alias overlaps payload")

        if pip_deps:
            vendor = PurePosixPath("lib", package, "deps")
            for dest in data_files:
                path = PurePosixPath(dest)
                if path.is_relative_to(vendor) or vendor.is_relative_to(path):
                    raise GenerationError(f"payload overlaps pip destination: {dest}")

        if entry:
            command = manifest["BUILD"].get("ENTRY_POINT", "")
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.+-]*", command):
                raise GenerationError("set BUILD.ENTRY_POINT to a safe command name")
            if "bin" in data_files or f"bin/{command}" in (data_files.keys() | aliases):
                raise GenerationError(f"payload overlaps generated command: {command}")
            if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_.]*:[a-zA-Z_][a-zA-Z0-9_]*", entry):
                raise GenerationError("PYTHON_ENTRY_POINT must be module:function")

        control: dict[str, Any] = {
            "Package": package,
            "Version": version,
            "Architecture": architecture,
            "Maintainer": maintainer,
            "Section": section,
            "Priority": priority,
            "Description": description,
        }
        if mapped_dependencies:
            control["Depends"] = mapped_dependencies
        if homepage:
            control["Homepage"] = homepage

        tool_manifest = {
            "control": control,
            "installation_prefix": prefix,
            "files_dir": files_dir,
            "data_files": data_files,
            "deb_dir": ".",
        }
        control_preview = (
            f"Package: {package}\n"
            f"Version: {version}\n"
            f"Architecture: {architecture}\n"
            f"Maintainer: {maintainer}\n"
            f"Section: {section}\n"
            f"Priority: {priority}\n"
            + (f"Depends: {', '.join(mapped_dependencies)}\n" if mapped_dependencies else "")
            + (f"Homepage: {homepage}\n" if homepage else "")
            + f"Description: {description}\n"
        )
        preview = write_text(output_dir, "debian/control", control_preview)
        tool_config = write_text(
            output_dir,
            "debian/termux-create-package.json",
            json.dumps(tool_manifest, indent=2, ensure_ascii=False) + "\n",
        )
        written = [preview, tool_config]
        if pip_deps:
            written.append(write_text(
                output_dir, "debian/requirements.txt", "\n".join(pip_deps) + "\n"
            ))
        if entry:
            module, function = entry.split(":")
            python = TERMUX_PREFIX + "/bin/python" if profile == "termux" else "/usr/bin/python3"
            launcher = write_text(output_dir, "debian/launcher", f"""#!{python} -I
import sys
from importlib import import_module
from pathlib import Path

root = Path(__file__).resolve().parent.parent / "lib" / {package!r}
sys.path[:0] = [str(root / "app"), str(root / "deps")]
raise SystemExit(getattr(import_module({module!r}), {function!r})())
""")
            launcher.chmod(0o755)
            written.append(launcher)
        return written
