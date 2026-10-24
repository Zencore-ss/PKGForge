"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from . import __version__
from .engine import build_deb, check_toolchains, generate, list_backends
from .errors import PkgForgeError
from .manifest import load_manifest, validate_manifest_data
from .versioning import (
    SEMVER_COMMANDS,
    find_git_root,
    initialize_semver_config,
    run_semver_forge,
)

EXAMPLE: dict[str, Any] = {
    "SCHEMA_VERSION": 1,
    "PROJECT": {
        "NAME": "ExampleApp",
        "VERSION": "1.0.0",
        "DESCRIPTION": "An example application",
        "LICENSE": "TBD",
        "MAINTAINER": "Example Maintainer <maintainer@example.invalid>",
        "HOMEPAGE": "https://example.invalid",
    },
    "BUILD": {
        "LANGUAGE": "python",
        "SYSTEM": "setuptools",
        "ENTRY_POINT": "example-app",
    },
    "DEPENDENCIES": {"BUILD": [], "RUNTIME": [], "OPTIONAL": []},
    "TARGETS": {
        "DEBIAN": {
            "ENABLED": True,
            "DEPENDENCY_MAP": [],
            "SECTION": "utils",
            "ARCHITECTURE": "all",
        },
        "ARCH": {
            "ENABLED": True,
            "ARCHITECTURE": "any",
            "DEPENDS": [],
            "MAKEDEPENDS": [],
            "SOURCES": [],
            "BUILD_COMMANDS": ["# TODO: add reviewed build command"],
            "PACKAGE_COMMANDS": ['# TODO: install files into "$pkgdir"'],
        },
        "APPIMAGE": {"ENABLED": True},
        "RPM": {"ENABLED": True, "RELEASE": "1"},
    },
    "PACKAGING": {
        "GENERATE_ONLY": True,
        "VALIDATE_ARTIFACTS": True,
        "OUTPUT_DIRECTORY": "dist",
    },
    "VERSIONING": {
        "STRATEGY": "semantic_versioning",
        "TAG_PREFIX": "v",
        "REQUIRE_CLEAN": True,
        "BREAKING_CHANGES": True,
        "UNKNOWN_COMMIT": "ignore",
        "MERGE_COMMITS": "ignore",
        "IGNORED_TYPES": ["docs", "style", "refactor", "test", "build", "ci", "chore"],
        "COMMIT_TYPES": {
            "FEAT": "minor",
            "FIX": "patch",
            "PERF": "patch",
            "REVERT": "patch",
        },
        "COMMIT_VERSION": True,
        "ANNOTATED_TAG": True,
        "NOTES_FILE": "CHANGELOG.md",
        "REQUIRE_CONFIRMATION": True,
        "RELEASE_WHEN_NO_CHANGES": False,
        "TEST_COMMANDS": [],
        "BUILD_COMMANDS": [],
        "ARTIFACT_PATHS": [],
        "SYNC_TARGETS": [],
    },
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pkgforge",
        description="Universal software packaging engine",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="create an example metadata file without overwriting")
    init.add_argument("path", type=Path)

    validate = sub.add_parser("validate", help="validate a JSON metadata file")
    validate.add_argument("manifest", type=Path)

    inspect = sub.add_parser("inspect", help="print a concise project summary")
    inspect.add_argument("manifest", type=Path)

    sub.add_parser("backends", help="list available generation backends")

    doctor = sub.add_parser(
        "doctor", help="check native packaging tools without executing them"
    )
    doctor.add_argument("--backend", choices=("debian", "arch", "rpm", "appimage"))
    doctor.add_argument("--profile", choices=("debian", "termux"))

    build = sub.add_parser(
        "build",
        help="build and inspect a Debian-family .deb package",
    )
    build.add_argument("manifest", type=Path)
    build.add_argument("--backend", required=True, choices=("debian",))
    build.add_argument("--output", required=True, type=Path)
    build.add_argument("--timeout", type=int, default=1800)

    gen = sub.add_parser(
        "generate",
        help="generate packaging definitions without executing them",
    )
    gen.add_argument("manifest", type=Path)
    gen.add_argument("--backend", required=True)
    gen.add_argument("--output", required=True, type=Path)

    version = sub.add_parser(
        "version",
        help="plan and manage semantic versions through SemVer Forge",
    )
    version.add_argument(
        "operation",
        help="init, current, doctor, status, next, bump, sync, release, changelog, or verification",
    )
    version.add_argument("operation_args", nargs=argparse.REMAINDER)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "init":
            if args.path.exists():
                raise PkgForgeError(f"refusing to overwrite existing file: {args.path}")
            validate_manifest_data(EXAMPLE)
            args.path.parent.mkdir(parents=True, exist_ok=True)
            with args.path.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(EXAMPLE, stream, indent=2)
                stream.write("\n")
            print(f"Created {args.path}")
            return 0

        if args.command == "validate":
            data = load_manifest(args.manifest)
            print(f"Valid: {args.manifest} (schema version {data['SCHEMA_VERSION']})")
            return 0

        if args.command == "inspect":
            data = load_manifest(args.manifest)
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
            report = check_toolchains(args.backend, args.profile)
            print(json.dumps(report, indent=2))
            return 0 if report["AVAILABLE"] else 1

        if args.command == "build":
            artifact = build_deb(args.manifest, args.output, args.timeout)
            print(f"Built and inspected package: {artifact}")
            return 0

        if args.command == "generate":
            data = load_manifest(args.manifest)
            written = generate(data, args.backend, args.output)
            print(f"Generated {len(written)} file(s):")
            for item in written:
                print(f"  {item}")
            print(
                "No build commands were executed. "
                "Review generated files before using native tools."
            )
            return 0

        if args.command == "version":
            if args.operation == "init":
                if len(args.operation_args) > 1:
                    raise PkgForgeError(
                        "usage: pkgforge version init [PATH_TO_PKGFORGE_JSON]"
                    )
                manifest_path = (
                    Path(args.operation_args[0])
                    if args.operation_args
                    else Path("pkgforge.json")
                )
                config_path = initialize_semver_config(manifest_path)
                print(f"Created {config_path}")
                print(
                    "SemVer Forge reads PROJECT.VERSION from the canonical JSON manifest. "
                    "No release action was performed."
                )
                return 0

            if args.operation not in SEMVER_COMMANDS:
                allowed = ", ".join(["init", *sorted(SEMVER_COMMANDS)])
                raise PkgForgeError(
                    f"unknown version operation {args.operation!r}; "
                    f"supported operations: {allowed}"
                )

            root = find_git_root(Path.cwd())
            manifest_path = root / "pkgforge.json"
            load_manifest(manifest_path)
            config_path = root / ".semver-forge.toml"
            if not config_path.is_file():
                raise PkgForgeError(
                    f"SemVer Forge configuration is missing: {config_path}; "
                    "run 'pkgforge version init' first"
                )
            return run_semver_forge(root, [args.operation, *args.operation_args])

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
