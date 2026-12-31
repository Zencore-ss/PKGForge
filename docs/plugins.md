# Backend plugins

pkgForge discovers installed backend plugins through Python package entry points in the `pkgforge.backends` group.

## Plugin contract

A plugin entry point must use a stable lowercase identifier and expose either a subclass of `pkgforge.backends.Backend` or an instance of that class. The entry-point name must exactly match the backend's `name`.

A backend implements:

```python
from pathlib import Path
from typing import Any

from pkgforge.backends import Backend


class ExampleBackend(Backend):
    name = "example"
    description = "Example packaging definition generator"
    supported_platforms = ("linux",)
    generated_files = ("example-build.txt",)

    def generate(
        self,
        manifest: dict[str, Any],
        output_dir: Path,
    ) -> list[Path]:
        # Write only beneath output_dir. Do not execute generated definitions here.
        ...
```

The package exposing this backend declares an entry point in its own `pyproject.toml`:

```toml
[project.entry-points."pkgforge.backends"]
example = "example_pkg.backend:ExampleBackend"
```

The module path and class name must match the actual plugin package.

## Rules

- The backend's `generate(manifest, output_dir)` method returns the paths it created.
- The generator must not invoke native build tools or execute the generated recipe.
- The generator must not overwrite files. Use the provided safe writer or equivalent exclusive-write behavior.
- Backend-specific options belong under `TARGETS.EXAMPLE` and must be documented.
- The plugin entry-point name, `Backend.name`, and target section must agree.
- A plugin cannot shadow a built-in identifier or another installed plugin.
- Broken entry points fail with an actionable error rather than being silently skipped.
- Installed plugin code executes when pkgForge discovers backends. Only install plugins from sources you trust.

## Current limitation

The plugin contract currently exposes a validated Python mapping instead of a separate typed data model. The contract will evolve under explicit compatibility rules as the schema stabilizes.
