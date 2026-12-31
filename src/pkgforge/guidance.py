"""Opt-in terminal prompts for Debian-family package metadata."""

from __future__ import annotations

import re
import tempfile
import tomllib
from pathlib import Path
from typing import Any

from .backends.debian import DebianBackend, _valid_package_name
from .errors import PkgForgeError
from .manifest import validate_manifest_data


def ask(label: str, default: str = "") -> str:
    hint = f" [{default}]" if default else ""
    try:
        value = input(f"{label}{hint} > ").strip()
    except (EOFError, KeyboardInterrupt) as exc:
        raise PkgForgeError("setup cancelled") from exc
    if value == ":quit":
        raise PkgForgeError("setup cancelled")
    return value or default


def map_dependencies(data: dict[str, Any]) -> None:
    """Preserve configured mappings and ask only for unresolved runtime requirements."""
    target = data["TARGETS"].get("DEBIAN")
    if target is None or not target.get("ENABLED", True):
        raise PkgForgeError("interactive mapping requires an enabled Debian target")
    native = {item["DEPENDENCY"] for item in target.get("DEPENDENCY_MAP", [])}
    pip = target.get("PIP_DEPENDENCIES", [])
    for requirement in data["DEPENDENCIES"].get("RUNTIME", []):
        if requirement in native or requirement in pip:
            continue
        while True:
            answer = ask(f"{requirement!r} — native package name, :pip for wheels, or :quit")
            if answer == ":pip":
                pip = target.setdefault("PIP_DEPENDENCIES", [])
                pip.append(requirement)
                break
            if _valid_package_name(answer):
                target.setdefault("DEPENDENCY_MAP", []).append(
                    {"DEPENDENCY": requirement, "PACKAGE": answer}
                )
                native.add(requirement)
                break
            print("Enter a lowercase native package name or :pip.")


def _payload(root: Path, source: str, destination: str) -> dict[str, Any]:
    path = root / source
    if not source or Path(source).is_absolute() or ".." in Path(source).parts:
        raise PkgForgeError("choose a relative file or subdirectory inside the project")
    if root not in path.resolve().parents or not (path.is_file() or path.is_dir()):
        raise PkgForgeError(f"missing or unsafe payload source: {source!r}")
    item: dict[str, Any] = {"SOURCE": source, "DESTINATION": destination}
    if path.is_dir():
        item["RECURSIVE"] = True
    return item


def _python_payload(
    root: Path, data: dict[str, Any], target: dict[str, Any]
) -> list[dict[str, Any]]:
    command = data["BUILD"].get("ENTRY_POINT", "")
    script = ""
    if command:
        project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        value = project["project"]["scripts"][command]
        if isinstance(value, str):
            script = value
    entry = ask("Python module:function or - for manual payload", script or "-")
    if entry == "-":
        return []
    target["PYTHON_ENTRY_POINT"] = entry
    data["BUILD"]["ENTRY_POINT"] = ask("Installed command", command or target["PACKAGE_NAME"])
    module = entry.split(":")[0].split(".")[0]
    candidates = [f"src/{module}", module, f"src/{module}.py", f"{module}.py"]
    default = next((path for path in candidates if (root / path).exists()), "")
    source = ask("Python package directory or module file", default)
    name = module if (root / source).is_dir() else f"{module}.py"
    return [_payload(root, source, f"lib/{target['PACKAGE_NAME']}/app/{name}")]


def guide(data: dict[str, Any], root: Path) -> None:
    """Prepare one Debian-family target and check its recipe before saving."""
    print("Enter accepts the displayed default. Type :quit to cancel.")
    target = data["TARGETS"]["DEBIAN"]
    target["PROFILE"] = ask("Profile (debian or termux)", target["PROFILE"])
    package = re.sub(r"[^a-z0-9+.-]+", "-", data["PROJECT"]["NAME"].lower()).strip("-+.")
    target["PACKAGE_NAME"] = ask("Native package name", package)
    data["TARGETS"] = {"DEBIAN": target}
    data["PACKAGING"]["GENERATE_ONLY"] = False
    files = _python_payload(root, data, target)
    while True:
        source = ask("Additional source (blank to finish)" if files else "Payload source")
        if files and not source:
            break
        destination = ask("Destination relative to the installation prefix")
        files.append(_payload(root, source, destination))
    target["DATA_FILES"] = files
    map_dependencies(data)
    if target.get("PIP_DEPENDENCIES"):
        directory = ask("Local wheel directory (blank for pip index)")
        if directory:
            if not (root / directory).is_dir():
                raise PkgForgeError(f"WHEELHOUSE is not a directory: {directory}")
            target["WHEELHOUSE"] = directory
        if ask("Resolve transitive pip dependencies? (yes/no)", "yes").lower() in {"no", "n"}:
            target["PIP_NO_DEPS"] = True
            extra = ask("Additional pure Python requirements (space separated)")
            target["PIP_DEPENDENCIES"].extend(extra.split())
    native = ask("Additional native dependencies (space separated)")
    if native:
        target["DEPENDS"] = native.split()
    data["PACKAGING"]["OUTPUT_DIRECTORY"] = ask("Output directory", "dist")
    validate_manifest_data(data)
    with tempfile.TemporaryDirectory() as preview:
        DebianBackend().generate(data, Path(preview))
    print(f"Package {target['PACKAGE_NAME']} for {target['PROFILE']}")
    for item in files:
        print(f"  {item['SOURCE']} -> {item['DESTINATION']}")
    if ask("Save this manifest? (yes/no)", "no").lower() not in {"yes", "y"}:
        raise PkgForgeError("setup cancelled")
