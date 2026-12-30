"""Fail on undocumented public methods, reachable models, or domain attributes."""

from __future__ import annotations

import importlib
import inspect
import re
import sys
from enum import Enum
from pathlib import Path

from docs_api import (
    ALIASES,
    CLIENTS,
    EF,
    HSR,
    MODEL_PAGES,
    ROOT,
    attribute_docs,
    exposed_models,
    local_models,
    model_registry,
    public_model_methods,
    public_properties,
    qualified,
    resolve,
    section_docs,
)


def argument_errors(obj: object, doc: str | None = None) -> list[str]:
    """Detect newly undocumented or stale argument names for public clients."""
    actual = set(inspect.signature(obj).parameters) - {"self", "cls"}
    documented = section_docs(doc if doc is not None else inspect.getdoc(obj) or "", "Args")
    name = getattr(obj, "__qualname__", str(obj))
    errors = [f"Missing argument description: {name}.{key}." for key in sorted(actual - documented.keys())]
    errors.extend(f"Stale argument description: {name}.{key}." for key in sorted(documented.keys() - actual))
    return errors


def check() -> list[str]:
    errors: list[str] = []
    registry = model_registry()
    for path, (page, methods) in CLIENTS.items():
        client = resolve(path)
        errors.extend(argument_errors(client, inspect.getdoc(client)))
        discovered = {
            name
            for name, value in vars(client).items()
            if not name.startswith("_") and inspect.isfunction(value)
        }
        for name in sorted(discovered - set(methods)):
            errors.append(f"Add public method {path}.{name} to scripts/docs_api.py and its capability map.")
        content = (ROOT / "docs" / page).read_text(encoding="utf-8")
        game = page.split("/")[1]
        overview = f"games/{game}/index.md"
        capabilities = (ROOT / "docs" / overview).read_text(encoding="utf-8")
        mapped = set(re.findall(r"^\|[^|\n]*\|\s*`([a-z_]\w*)\(", capabilities, re.MULTILINE))
        for name in sorted(set(methods) - mapped):
            errors.append(f"Missing capability-map row: {name} in {overview}.")
        for name in sorted(mapped - set(methods)):
            errors.append(f"Stale capability-map row: {name} in {overview}.")
        for name in methods:
            if name not in discovered:
                errors.append(f"Remove stale method {path}.{name} from the inventory.")
                continue
            if f"::: {path}.{name}" not in content:
                errors.append(f"Missing method directive: {path}.{name} in {page}.")
            if not inspect.getdoc(getattr(client, name)):
                errors.append(f"Missing method docstring: {path}.{name}.")
            errors.extend(argument_errors(getattr(client, name)))
    errors.extend(argument_errors(resolve("prydwen.client.Prydwen").clear_cache))
    for cls in sorted(exposed_models() - registry.keys(), key=qualified):
        errors.append(f"Reachable domain type has no canonical page: {qualified(cls)}.")
    # Also catch a new module or an unassigned class in a partitioned module.
    for prefix in (EF, HSR):
        package = importlib.import_module(prefix)
        for file in sorted(Path(package.__file__).parent.glob("*.py")):
            if file.stem == "__init__":
                continue
            module = importlib.import_module(f"{prefix}.{file.stem}")
            for cls in local_models(module):
                if cls not in registry:
                    errors.append(f"Domain type has no canonical page: {qualified(cls)}.")
            for name, obj in vars(module).items():
                if (
                    not name.startswith("_")
                    and inspect.isclass(obj)
                    and obj.__module__ == module.__name__
                    and obj.__name__ != name
                    and f"{module.__name__}.{name}" not in ALIASES
                ):
                    errors.append(f"Register compatibility alias {module.__name__}.{name} explicitly.")
    for alias, canonical in ALIASES.items():
        if resolve(alias) is not resolve(canonical) or resolve(canonical) not in registry:
            errors.append(f"Compatibility alias no longer resolves to its canonical model: {alias}.")
    for page in MODEL_PAGES:
        file = ROOT / "docs" / page.path
        if not file.is_file() or "<!-- generated-model-reference -->" not in file.read_text(encoding="utf-8"):
            errors.append(f"Missing generation marker in {page.path}.")
    fields = 0
    for cls in registry:
        if not inspect.getdoc(cls):
            errors.append(f"Missing class docstring: {qualified(cls)}.")
        descriptions = attribute_docs(cls)
        if issubclass(cls, Enum):
            for name in cls.__members__:
                if not descriptions.get(name):
                    errors.append(f"Missing enum member description: {qualified(cls)}.{name}.")
            continue
        for name, field in cls.model_fields.items():
            fields += 1
            if not descriptions.get(name) and not field.description:
                errors.append(f"Missing semantic Attributes description: {qualified(cls)}.{name}.")
        for name, prop in public_properties(cls).items():
            fields += 1
            if not descriptions.get(name) and not inspect.getdoc(prop.fget):
                errors.append(f"Missing property description: {qualified(cls)}.{name}.")
        for name, method in public_model_methods(cls).items():
            if not inspect.getdoc(method):
                errors.append(f"Missing custom model-method docstring: {qualified(cls)}.{name}.")
    if not errors:
        print(
            f"API coverage passed: {len(CLIENTS)} clients, {sum(len(data[1]) for data in CLIENTS.values())} data methods, {len(registry)} domain types, {fields} field/property contracts."
        )
    return errors


if __name__ == "__main__":
    problems = check()
    if problems:
        print(
            "Documentation coverage failed:\n" + "\n".join(f"- {problem}" for problem in problems),
            file=sys.stderr,
        )
        raise SystemExit(1)
