"""Built-in backend registry plus installed third-party plugin discovery."""

from __future__ import annotations

import re
from importlib.metadata import entry_points

from ..errors import PkgForgeError
from .appimage import AppImageBackend
from .arch import ArchBackend
from .base import Backend
from .debian import DebianBackend
from .rpm import RPMBackend

ENTRY_POINT_GROUP = "pkgforge.backends"
_BACKEND_NAME = re.compile(r"^[a-z][a-z0-9_-]*$")

_BUILTIN_BACKENDS: tuple[Backend, ...] = (
    DebianBackend(),
    ArchBackend(),
    AppImageBackend(),
    RPMBackend(),
)


def get_backends() -> dict[str, Backend]:
    """Return built-in and installed entry-point backends by stable identifier.

    Loading an installed entry point imports and executes its Python module. Only install
    backend plugins from sources you trust. pkgForge does not load plugins merely to show
    top-level CLI help.
    """
    registry = {backend.name: backend for backend in _BUILTIN_BACKENDS}
    try:
        plugins = entry_points(group=ENTRY_POINT_GROUP)
        for plugin in plugins:
            if plugin.name in registry:
                raise PkgForgeError(
                    f"backend plugin {plugin.name!r} conflicts with a built-in backend"
                )
            try:
                loaded = plugin.load()
            except Exception as exc:
                raise PkgForgeError(
                    f"could not load backend plugin {plugin.name!r}: {exc}"
                ) from exc

            if isinstance(loaded, type) and issubclass(loaded, Backend):
                backend = loaded()
            elif isinstance(loaded, Backend):
                backend = loaded
            else:
                raise PkgForgeError(
                    f"backend plugin {plugin.name!r} must reference a Backend subclass "
                    "or Backend instance"
                )

            if not _BACKEND_NAME.fullmatch(backend.name):
                raise PkgForgeError(
                    f"backend plugin {plugin.name!r} declared invalid name {backend.name!r}"
                )
            if backend.name != plugin.name:
                raise PkgForgeError(
                    f"backend plugin entry point {plugin.name!r} declares mismatched "
                    f"backend name {backend.name!r}"
                )
            if backend.name in registry:
                raise PkgForgeError(f"duplicate backend identifier: {backend.name!r}")
            registry[backend.name] = backend
    except PkgForgeError:
        raise
    except Exception as exc:
        raise PkgForgeError(f"could not discover backend plugins: {exc}") from exc

    return registry


__all__ = ["Backend", "ENTRY_POINT_GROUP", "get_backends"]
