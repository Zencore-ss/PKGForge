"""Initial packaging backends."""

from .appimage import AppImageBackend
from .arch import ArchBackend
from .base import Backend
from .debian import DebianBackend

_BACKENDS: tuple[Backend, ...] = (DebianBackend(), ArchBackend(), AppImageBackend())


def get_backends() -> dict[str, Backend]:
    """Return registered backend instances by stable name."""
    return {backend.name: backend for backend in _BACKENDS}


__all__ = ["Backend", "get_backends"]
