"""Opt-in terminal prompts for Debian-family package metadata."""

from __future__ import annotations

from typing import Any

from .backends.debian import _valid_package_name
from .errors import PkgForgeError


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
