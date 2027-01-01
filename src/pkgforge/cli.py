"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from . import __version__
from .backends.debian import TERMUX_PREFIX
from .discovery import discover_debian
from .engine import build_arch, build_deb, check_toolchains, generate, list_backends
from .errors import PkgForgeError
from .guidance import guide, map_dependencies
from .manifest import load_manifest, validate_manifest_data
from .master import MASTER_CONFIG_NAME, load_master_config, master_project

_PYTHON_BUILD_SYSTEMS = {
    "setuptools.build_meta": "setuptools",
    "flit_core.buildapi": "flit",
    "hatchling.build": "hatch",
    "pdm.backend": "pdm",
    "poetry.core.masonry.api": "poetry",
}


def _on_termux() -> bool:
    return os.environ.get("PREFIX") == TERMUX_PREFIX or sys.base_prefix == TERMUX_PREFIX


def _select_backend(data: dict[str, Any], *, build: bool) -> str:
    enabled = [
        name.lower() for name, cfg in data["TARGETS"].items()
        if cfg.get("ENABLED", True) and (not build or name in {"DEBIAN", "ARCH"})
    ]
    if len(enabled) == 1:
        return enabled[0]
    if "debian" in enabled and (_on_termux() or Path("/etc/debian_version").exists()):
        return "debian"
    if "arch" in enabled and Path("/etc/arch-release").exists():
        return "arch"
    raise PkgForgeError("cannot select a unique enabled target, specify --backend")


def _default_targets() -> dict[str, Any]:
    return {
        "DEBIAN": {"ENABLED": True, "PROFILE": "termux" if _on_termux() else "debian"},
        "ARCH": {"ENABLED": True},
        "APPIMAGE": {"ENABLED": True},
        "RPM": {"ENABLED": True, "RELEASE": "1"},
    }


def _default_packaging() -> dict[str, Any]:
    return {
        "GENERATE_ONLY": True,
        "VALIDATE_ARTIFACTS": True,
        "OUTPUT_DIRECTORY": "dist",
    }


def _license_text(license_field: Any) -> str:
    if isinstance(license_field, str) and license_field.strip():
        return license_field
    if isinstance(license_field, dict):
        text = license_field.get("text")
        if isinstance(text, str) and text.strip():
            return text
        file_name = license_field.get("file")
        if isinstance(file_name, str) and file_name.strip():
            return f"see {file_name}"
    return "unknown"


def _maintainer_text(author: Any) -> str | None:
    if isinstance(author, str) and author.strip():
        return author
    if isinstance(author, dict):
        name = author.get("name")
        email = author.get("email")
        if isinstance(name, str) and name.strip():
            if isinstance(email, str) and email.strip():
                return f"{name} <{email}>"
            return name
    return None


def _homepage_from_urls(urls: Any) -> str | None:
    if not isinstance(urls, dict):
        return None
    for key in ("Homepage", "homepage", "Repository", "repository", "Source", "source"):
        value = urls.get(key)
        if isinstance(value, str) and "://" in value:
            return value
    return None


def _manifest_from_pyproject(root: Path, data: dict[str, Any]) -> dict[str, Any]:
    project = data.get("project")
    if not isinstance(project, dict):
        project = {}
    name = project.get("name")
    if not isinstance(name, str) or not name.strip():
        name = root.name or "project"
    version = project.get("version")
    if not isinstance(version, str) or not version.strip():
        version = "0.1.0"
    description = project.get("description")
    if not isinstance(description, str) or not description.strip():
        description = f"{name} project"

    manifest_project: dict[str, Any] = {
        "NAME": name,
        "VERSION": version,
        "DESCRIPTION": description,
        "LICENSE": _license_text(project.get("license")),
    }
    authors = project.get("authors")
    if isinstance(authors, list):
        maintainer = next(
            (text for text in (_maintainer_text(a) for a in authors) if text), None
        )
        if maintainer:
            manifest_project["MAINTAINER"] = maintainer
    homepage = _homepage_from_urls(project.get("urls"))
    if homepage:
        manifest_project["HOMEPAGE"] = homepage

    build_system = data.get("build-system")
    if not isinstance(build_system, dict):
        build_system = {}
    backend = build_system.get("build-backend")
    if isinstance(backend, str) and backend in _PYTHON_BUILD_SYSTEMS:
        system = _PYTHON_BUILD_SYSTEMS[backend]
    else:
        system = "setuptools"
    manifest_build: dict[str, Any] = {"LANGUAGE": "python", "SYSTEM": system}
    scripts = project.get("scripts")
    if isinstance(scripts, dict) and scripts:
        manifest_build["ENTRY_POINT"] = sorted(scripts)[0]

    build_requires = build_system.get("requires")
    if not isinstance(build_requires, list):
        build_requires = []
    runtime = project.get("dependencies")
    if not isinstance(runtime, list):
        runtime = []
    optional: list[str] = []
    optional_dependencies = project.get("optional-dependencies")
    if isinstance(optional_dependencies, dict):
        for extra in optional_dependencies.values():
            if isinstance(extra, list):
                optional.extend(str(item) for item in extra)

    return {
        "SCHEMA_VERSION": 1,
        "PROJECT": manifest_project,
        "BUILD": manifest_build,
        "DEPENDENCIES": {
            "BUILD": [str(item) for item in build_requires],
            "RUNTIME": [str(item) for item in runtime],
            "OPTIONAL": optional,
        },
        "TARGETS": _default_targets(),
        "PACKAGING": _default_packaging(),
    }


def _manifest_fallback(root: Path) -> dict[str, Any]:
    name = root.name or "project"
    return {
        "SCHEMA_VERSION": 1,
        "PROJECT": {
            "NAME": name,
            "VERSION": "0.1.0",
            "DESCRIPTION": f"{name} project",
            "LICENSE": "unknown",
        },
        "BUILD": {"LANGUAGE": "unknown", "SYSTEM": "unknown"},
        "DEPENDENCIES": {"BUILD": [], "RUNTIME": [], "OPTIONAL": []},
        "TARGETS": _default_targets(),
        "PACKAGING": _default_packaging(),
    }


def derive_manifest(root: Path) -> tuple[dict[str, Any], str]:
    """Build a manifest from the project files found under root.

    Precedence: .forge.toml master config overlays pyproject.toml, which
    overlays built-in defaults.
    """
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            raise PkgForgeError(f"cannot read {pyproject}: {exc}") from exc
        manifest, source = _manifest_from_pyproject(root, data), "pyproject.toml"
    else:
        manifest, source = _manifest_fallback(root), "defaults"
    master = load_master_config(root)
    if master is not None:
        manifest["PROJECT"].update(master_project(master))
        source = f"{MASTER_CONFIG_NAME} + {source}"
    return manifest, source


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pkgforge",
        description="Universal software packaging engine",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser(
        "init",
        help="create a manifest derived from project files without overwriting",
    )
    init.add_argument(
        "path",
        type=Path,
        nargs="?",
        default=Path("pkgforge.toml"),
        help="manifest path (default: ./pkgforge.toml, legacy: .json)",
    )

    init.add_argument(
        "--guided", "--interactive", action="store_true",
        help="configure Debian or Termux payloads and dependencies interactively",
    )

    validate = sub.add_parser("validate", help="validate manifest structure and report missing Debian payloads")
    validate.add_argument(
        "manifest", nargs="?", type=Path, help="default: ./pkgforge.toml, then ./pkgforge.json"
    )

    inspect = sub.add_parser("inspect", help="print a concise project summary")
    inspect.add_argument(
        "manifest", nargs="?", type=Path, help="default: ./pkgforge.toml, then ./pkgforge.json"
    )

    sub.add_parser("backends", help="list available generation backends")

    doctor = sub.add_parser(
        "doctor", help="check native packaging tools without executing them"
    )
    doctor.add_argument("--backend", choices=("debian", "arch", "rpm", "appimage"))
    doctor.add_argument("--profile", choices=("debian", "termux"))

    build = sub.add_parser(
        "build",
        help="build and inspect a native package artifact",
    )
    build.add_argument(
        "manifest", nargs="?", type=Path, help="default: ./pkgforge.toml, then ./pkgforge.json"
    )
    build.add_argument("--backend", choices=("debian", "arch"), help="default: auto-detect")
    build.add_argument("--output", type=Path, help="default: manifest OUTPUT_DIRECTORY or dist")
    build.add_argument("--timeout", type=int, default=1800)

    gen = sub.add_parser(
        "generate",
        help="generate packaging definitions without executing them",
    )
    gen.add_argument(
        "manifest", nargs="?", type=Path, help="default: ./pkgforge.toml, then ./pkgforge.json"
    )
    gen.add_argument("--backend", help="default: auto-detect enabled target")
    gen.add_argument("--output", type=Path, help="default: manifest OUTPUT_DIRECTORY or dist")

    for command in (gen, build):
        command.add_argument(
            "--interactive", action="store_true",
            help="choose native or pip mappings for missing Debian dependencies for this run",
        )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "init":
            if args.path.exists():
                raise PkgForgeError(f"refusing to overwrite existing file: {args.path}")
            data, source = derive_manifest(args.path.parent)
            if args.guided:
                guide(data, args.path.parent.resolve())
            else:
                target = data["TARGETS"]["DEBIAN"]
                default = target.pop("PROFILE", None)
                recipe = discover_debian(data, args.path.parent)
                if recipe:
                    source += f" + {recipe} for Debian"
                elif default:
                    target["PROFILE"] = default
            validate_manifest_data(data)
            if args.path.suffix.lower() == ".toml":
                try:
                    import tomli_w
                except ImportError as exc:
                    raise PkgForgeError(
                        "TOML generation requires tomli-w. Run python -m pip install tomli-w"
                    ) from exc
                content = tomli_w.dumps(data)
            else:
                content = json.dumps(data, indent=2) + "\n"
            args.path.parent.mkdir(parents=True, exist_ok=True)
            with args.path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(content)
            print(f"Created {args.path} (derived from {source})")
            return 0

        if args.command in {"validate", "inspect", "build", "generate"}:
            if args.manifest is None:
                args.manifest = Path("pkgforge.toml")
                if not args.manifest.exists() and Path("pkgforge.json").is_file():
                    args.manifest = Path("pkgforge.json")
            data = load_manifest(args.manifest)
            if args.command in {"generate", "build"}:
                args.backend = args.backend or _select_backend(data, build=args.command == "build")
                if args.backend == "debian":
                    recipe = discover_debian(data, args.manifest.parent)
                    if recipe:
                        print(f"Using {recipe} for Debian (manifest unchanged)")
                        validate_manifest_data(data)
                if args.backend == "debian" and _on_termux() and "DEBIAN" in data["TARGETS"]:
                    data["TARGETS"]["DEBIAN"].setdefault("PROFILE", "termux")
                if args.interactive:
                    if args.backend != "debian":
                        raise PkgForgeError("--interactive requires the debian backend")
                    map_dependencies(data)
                    validate_manifest_data(data)
            if args.command in {"generate", "build"} and args.output is None:
                directory = data["PACKAGING"].get("OUTPUT_DIRECTORY", "dist")
                args.output = args.manifest.parent / directory

        if args.command == "validate":
            target = data["TARGETS"].get("DEBIAN")
            if target is not None and target.get("ENABLED", True) and not target.get("DATA_FILES"):
                try:
                    recipe = discover_debian(data, args.manifest.parent)
                    if recipe:
                        validate_manifest_data(data)
                        print(f"Debian payload discovered from {recipe}")
                    else:
                        print("Warning: no Debian payload. Use pkgforge init --guided "
                              "new.toml to select files.", file=sys.stderr)
                except PkgForgeError as exc:
                    print(f"Warning: Debian payload discovery failed: {exc}", file=sys.stderr)
            print(f"Valid manifest structure: {args.manifest} (schema version {data['SCHEMA_VERSION']})")
            return 0

        if args.command == "inspect":
            project = data["PROJECT"]
            enabled = [
                name.lower()
                for name, cfg in data["TARGETS"].items()
                if cfg.get("ENABLED", True) is True
            ]
            print(f"{project['NAME']} {project['VERSION']}\n{project['DESCRIPTION']}")
            print(f"Build: {data['BUILD']['LANGUAGE']} / {data['BUILD']['SYSTEM']}")
            print(f"Enabled targets: {', '.join(enabled) or '(none)'}")
            return 0

        if args.command == "backends":
            print(json.dumps(list_backends(), indent=2))
            return 0

        if args.command == "doctor":
            if args.backend == "debian" and not args.profile and _on_termux():
                args.profile = "termux"
            report = check_toolchains(args.backend, args.profile)
            print(json.dumps(report, indent=2))
            return 0 if report["AVAILABLE"] else 1

        if args.command == "build":
            artifact = (
                build_deb(args.manifest, args.output, args.timeout, manifest_data=data)
                if args.backend == "debian"
                else build_arch(args.manifest, args.output, args.timeout)
            )
            print(f"Built and inspected package: {artifact}")
            return 0

        if args.command == "generate":
            written = generate(data, args.backend, args.output)
            print(f"Generated {len(written)} file(s):")
            for item in written:
                print(f"  {item}")
            print(
                "No build commands were executed. "
                "Review generated files before using native tools."
            )
            return 0

        parser.error("unhandled command")
    except PkgForgeError as exc:
        print(f"pkgforge: error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"pkgforge: filesystem error: {exc}", file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
