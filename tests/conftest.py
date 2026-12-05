import json
from typing import Any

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
}


def clone_example() -> dict[str, Any]:
    return json.loads(json.dumps(EXAMPLE))
