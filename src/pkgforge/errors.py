"""Typed user-facing errors."""


class PkgForgeError(Exception):
    """Base class for expected pkgForge failures."""


class ManifestError(PkgForgeError):
    """Raised when a manifest cannot be parsed or validated."""


class GenerationError(PkgForgeError):
    """Raised when backend generation fails safely."""
