"""Import route files and expose their default component."""

from __future__ import annotations

import functools
import hashlib
import sys
from pathlib import Path
from types import ModuleType

from ruo import Component

__all__ = ["RouterError", "loadComponent"]


class RouterError(RuntimeError):
    """Raised for invalid router usage or invalid route modules."""


@functools.cache
def loadComponent(path: Path) -> Component:
    """Execute the route file at *path* and return its ``default`` component."""
    source = path.read_text(encoding="utf-8")
    try:
        from ruo_lang import transform
    except ImportError:
        pass
    else:
        source = transform(source, str(path))
    digest = hashlib.sha256(str(path).encode()).hexdigest()[:16]
    module_name = f"_ruo_route_{digest}"
    module = ModuleType(module_name)
    module.__file__ = str(path)
    previous = sys.modules.get(module_name)
    sys.modules[module_name] = module
    try:
        exec(compile(source, str(path), "exec", dont_inherit=True), module.__dict__)
        component = getattr(module, "default", None)
        if not isinstance(component, Component):
            raise RouterError(f"route file {path} must define a default component")
    except BaseException:
        if previous is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = previous
        raise
    return component
