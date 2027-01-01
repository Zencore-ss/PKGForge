"""Translate a declared, architecture-independent Termux payload for Debian."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from .errors import PkgForgeError

_MODULE = re.compile(r'exec python3? -m ([A-Za-z_]\w*(?:\.\w+)*?) "\$@"')
_SITE = re.compile(r"lib/python3(?:\.\d+)?/site-packages/(.+)")


def _source(root: Path, name: str) -> Path:
    path = root / name
    if (not name or Path(name).is_absolute() or ".." in Path(name).parts
            or not path.resolve().is_relative_to(root) or not (path.is_file() or path.is_dir())):
        raise PkgForgeError(f"Missing or unsafe Termux payload source: {name!r}")
    return path


def _read(path: Path) -> dict[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise PkgForgeError(f"Expected a regular packaging file: {path}")
    try:
        recipe = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
    except (YAMLError, UnicodeError) as exc:
        raise PkgForgeError(f"Cannot read {path}: {exc}") from exc
    if (not isinstance(recipe, dict) or not isinstance(recipe.get("control"), dict)
            or not isinstance(recipe.get("data_files"), dict) or not recipe["data_files"]):
        raise PkgForgeError(f"Expected control and data_files mappings in {path}")
    if recipe.get("control_files_dir") or recipe["control"].get("Architecture") != "all":
        raise PkgForgeError("Use init --guided for native packages or maintainer scripts")
    return recipe


def discover_debian(data: dict[str, Any], root: Path) -> str | None:
    """Fill only an empty Debian target. Never run project code or modify the recipe."""
    target = data["TARGETS"].get("DEBIAN")
    if (not target or not target.get("ENABLED", True) or target.get("PROFILE") == "termux"
            or target.keys() - {"ENABLED", "PROFILE"}):
        return None
    root = root.resolve()
    paths = [*root.glob("*-termux.yaml"), *root.glob("*-termux.yml")]
    if not paths:
        return None
    if len(paths) != 1:
        raise PkgForgeError("Multiple Termux recipes found. Use init --guided to select files.")
    recipe = _read(paths[0])
    control = recipe["control"]
    package = control.get("Package")
    if not isinstance(package, str) or not re.fullmatch(r"[a-z0-9][a-z0-9+.-]+", package):
        raise PkgForgeError("Expected a Debian-compatible control.Package")
    if not (root / ".forge.toml").exists() and not (root / "pyproject.toml").exists():
        project = data["PROJECT"]
        if project["NAME"] == root.name and project["VERSION"] == "0.1.0":
            project["NAME"] = package
            if "Version" in control:
                project["VERSION"] = str(control["Version"])
            if isinstance(control.get("Description"), str):
                project["DESCRIPTION"] = " ".join(control["Description"].split())
    deps = control.get("Depends", "")
    if not isinstance(deps, str):
        raise PkgForgeError("Expected a comma-separated control.Depends string")
    depends = []
    for dep in filter(None, map(str.strip, deps.split(","))):
        if dep not in {"python", "python3", "bash", "zsh", "perl", "coreutils"}:
            raise PkgForgeError(f"Map Termux dependency {dep!r} with init --guided")
        depends.append("python3" if dep == "python" else dep)

    files = []
    build = data["BUILD"]
    languages = set()
    for dest, record in recipe["data_files"].items():
        if (not isinstance(dest, str) or not isinstance(record, dict)
                or not isinstance(record.get("source"), str)
                or record.keys() - {"source", "perm", "source_recurse", "symlink_destinations"}):
            raise PkgForgeError(f"Unsupported Termux file mapping for {dest!r}")
        source = record["source"]
        path = _source(root, source)
        item: dict[str, Any] = {"SOURCE": source}
        site = _SITE.fullmatch(dest)
        if site:
            dest = f"lib/{package}/app/{site[1]}"
        if path.is_dir():
            if record.get("source_recurse") is not True:
                raise PkgForgeError(f"Recursive inclusion was not declared for {source}")
            item["RECURSIVE"] = True
        if str(record.get("perm", "644")) not in {"644", "755"}:
            raise PkgForgeError(f"Unsupported permissions for {source}")
        if str(record.get("perm")) == "755" or dest.startswith("bin/"):
            if not path.is_file():
                raise PkgForgeError(f"Expected a regular executable: {source}")
            item["EXECUTABLE"] = True
            with path.open("rb") as stream:
                lines = stream.read(4096).decode("utf-8", errors="replace").splitlines()
            if not lines:
                raise PkgForgeError(f"Empty executable: {source}")
            wrapper = _MODULE.fullmatch(lines[1]) if len(lines) == 2 else None
            if (wrapper and lines[0].endswith("/sh") and path.stat().st_size < 4096
                    and not record.get("symlink_destinations")
                    and re.fullmatch(r"bin/[\w.+-]+", dest)):
                module = wrapper[1]
                if "PYTHON_ENTRY_POINT" in target or "ENTRY_POINT" in build:
                    raise PkgForgeError("Ambiguous Python commands. Use init --guided.")
                target["PYTHON_ENTRY_POINT"] = f"{module}:main"
                build["ENTRY_POINT"] = dest[4:]
                languages.add("python")
                continue
            if lines[0].startswith("#!/data/"):
                raise PkgForgeError(f"Termux-only interpreter in {source}. Use init --guided.")
            shell = re.fullmatch(r"#!(?:/usr/bin/env |/bin/)(bash|zsh|sh)", lines[0])
            if shell:
                languages.add(shell[1])
                if shell[1] != "sh":
                    depends.append(shell[1])
        links = record.get("symlink_destinations", [])
        if not isinstance(links, list) or any(
            not isinstance(link, str) or not re.fullmatch(r"bin/[a-zA-Z0-9][\w.+-]*", link)
            for link in links
        ):
            raise PkgForgeError(f"Expected bin/ command aliases for {source}")
        if links:
            item["COMMAND_ALIASES"] = [link[4:] for link in links]
        item["DESTINATION"] = dest
        files.append(item)

    if "PYTHON_ENTRY_POINT" in target:
        module_path = target["PYTHON_ENTRY_POINT"].split(":")[0].replace(".", "/")
        expected = Path(f"lib/{package}/app/{module_path}.py")
        for item in files:
            dest_path = Path(item["DESTINATION"])
            if expected.is_relative_to(dest_path):
                script = _source(root, item["SOURCE"]) / expected.relative_to(dest_path)
                if (script.resolve().is_relative_to(root) and script.is_file()
                        and re.search(rb"^def main\(", script.read_bytes(), re.M)):
                    break
        else:
            raise PkgForgeError(f"Cannot verify a main function in the payload for {expected}")
    if not files:
        raise PkgForgeError("No installable files found. Use init --guided.")
    target.update(PROFILE="debian", PACKAGE_NAME=package, ARCHITECTURE="all",
                  DATA_FILES=files, DEPENDS=sorted(set(depends)))
    if build["LANGUAGE"] == "unknown" and languages:
        build.update(LANGUAGE="+".join(sorted(languages)), SYSTEM="none")
    if control.get("Maintainer"):
        data["PROJECT"].setdefault("MAINTAINER", control["Maintainer"])
    data["PACKAGING"]["GENERATE_ONLY"] = False
    return paths[0].name
