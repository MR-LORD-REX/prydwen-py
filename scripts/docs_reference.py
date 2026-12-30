"""MkDocs hook expanding model contracts directly from current Python source."""

from __future__ import annotations

import importlib
import inspect
import sys
from enum import Enum
from pathlib import Path
from types import UnionType
from typing import Annotated, Any, Literal, Union, get_args, get_origin, get_type_hints

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docs_api import (  # noqa: E402
    MODEL_PAGES,
    attribute_docs,
    model_registry,
    page_models,
    public_import,
    public_model_methods,
    public_properties,
    qualified,
)


def type_text(annotation: Any, registry: dict[type[Any], Any]) -> str:
    """Render compact annotations with canonical links for domain objects."""
    if annotation is type(None):
        return "`None`"
    if inspect.isclass(annotation) and annotation in registry:
        return f"[{annotation.__name__}][{qualified(annotation)}]"
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin in (Union, UnionType):
        return " \\| ".join(type_text(item, registry) for item in args)
    if origin is Annotated:
        return type_text(args[0], registry)
    if origin is Literal:
        return "Literal\\[" + ", ".join(f"`{value!r}`" for value in args) + "\\]"
    if origin:
        label = getattr(origin, "__name__", str(origin).replace("typing.", ""))
        return f"{label}\\[" + ", ".join(type_text(item, registry) for item in args) + "\\]"
    return f"`{getattr(annotation, '__name__', str(annotation).replace('typing.', ''))}`"


def cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").replace("``", "`")


def requirement(field: Any) -> str:
    if field.is_required():
        return "Required"
    if field.default_factory is not None:
        name = getattr(field.default_factory, "__name__", type(field.default_factory).__name__)
        return f"Factory: `{name}`"
    value = field.default
    if isinstance(value, Enum):
        return f"`{type(value).__name__}.{value.name}`"
    return f"`{cell(repr(value))}`"


def constraint_text(metadata: Any) -> str:
    """Use familiar comparison notation for common Pydantic constraints."""
    comparisons = {
        "gt": ">",
        "ge": "≥",
        "lt": "<",
        "le": "≤",
        "min_length": "length ≥",
        "max_length": "length ≤",
        "multiple_of": "multiple of",
    }
    for name, label in comparisons.items():
        value = getattr(metadata, name, None)
        if value is not None:
            return f"{label} {value}"
    return str(metadata)


def declaration(cls: type[Any], name: str) -> type[Any]:
    for base in cls.__mro__:
        if name in base.__dict__.get("__annotations__", {}) or name in base.__dict__:
            return base
    return cls


def model_block(cls: type[Any], registry: dict[type[Any], Any]) -> str:
    path = qualified(cls)
    methods = public_model_methods(cls) if issubclass(cls, BaseModel) else {}
    own_methods = [name for name in methods if name in cls.__dict__]
    result = [
        f"::: {path}",
        "    options:",
        "      heading_level: 2",
        "      show_root_heading: true",
        "      show_root_full_path: false",
        "      show_signature: false",
        "      show_bases: false",
        "      show_docstring_attributes: false",
        "      members: false",
        "",
        "```python",
        public_import(cls),
        "```",
        "",
    ]
    docs = attribute_docs(cls)
    if issubclass(cls, Enum):
        result.extend(["| Member | Value | Meaning |", "| --- | --- | --- |"])
        result.extend(
            f"| `{name}` | `{member.value}` | {cell(docs.get(name, ''))} |"
            for name, member in cls.__members__.items()
        )
        return "\n".join(result) + "\n"
    if not cls.model_fields and not public_properties(cls):
        return "\n".join(result) + "\n"
    result.extend(
        [
            "| Attribute | Type | Input / default | Output | Meaning |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for name, field in cls.model_fields.items():
        owner = declaration(cls, name)
        meaning = docs.get(name, field.description or "")
        if owner is not cls and owner in registry:
            meaning += f" Inherited from [{owner.__name__}][{qualified(owner)}]."
        constraints = [constraint_text(item) for item in field.metadata if str(item)]
        if constraints:
            meaning += " Constraints: " + "; ".join(f"`{cell(item)}`" for item in constraints) + "."
        if field.alias:
            meaning += f" Alias: `{cell(field.alias)}`."
        output = "Excluded runtime field" if field.exclude is True else "Stored field"
        result.append(
            f'| <span id="{path}.{name}"></span>`{name}` | {type_text(field.annotation, registry)} | {requirement(field)} | {output} | {cell(meaning)} |'
        )
    properties = public_properties(cls)
    for name, prop in properties.items():
        computed = cls.model_computed_fields.get(name)
        annotation = computed.return_type if computed else get_type_hints(prop.fget).get("return", Any)
        meaning = docs.get(name, inspect.getdoc(prop.fget) or "")
        category = "Computed, serialized" if computed else "Python property"
        result.append(
            f'| <span id="{path}.{name}"></span>`{name}` | {type_text(annotation, registry)} | Read only | {category} | {cell(meaning)} |'
        )
    for name in own_methods:
        result.extend(
            [
                "",
                f"::: {path}.{name}",
                "    options:",
                "      heading_level: 3",
                "      show_root_full_path: false",
                "      show_signature: true",
                "",
            ]
        )
    return "\n".join(result) + "\n"


def render_page(page_path: str) -> str:
    page = next(page for page in MODEL_PAGES if page.path == page_path)
    registry = model_registry()
    classes = page_models(page)
    contents = ["\n", "## On this page", "", '<div class="api-index" markdown>', ""]
    contents.extend(f"- [{obj.__name__}][{qualified(obj)}]" for obj in classes)
    contents.extend(["", "</div>", ""])
    contents.extend(
        [
            "",
            "Signatures and contracts below are generated from the installed source. **Required** means the input must be supplied, even when its type permits `None`. Factories are named without being executed. Stored and computed fields appear in ordinary serialization; Python properties and excluded runtime fields do not.",
            "",
        ]
    )
    for module_path in page.modules:
        module = importlib.import_module(module_path)
        aliases = [
            (name, value)
            for name, value in vars(module).items()
            if not name.startswith("_") and get_origin(value) is Literal
        ]
        if aliases and (not page.names or "ContentNode" in page.names):
            contents.extend(["### Accepted values", "", "| Type alias | Values |", "| --- | --- |"])
            for name, value in aliases:
                contents.append(
                    f'| <span id="{module_path}.{name}"></span>`{name}` | '
                    + ", ".join(f"`{item!r}`" for item in get_args(value))
                    + " |"
                )
            contents.append("")
    for obj in classes:
        contents.append(model_block(obj, registry))
    if page.path == "reference/star-rail/models/builds-and-recommendations.md":
        contents.extend(
            [
                "## Compatibility alias",
                "",
                "`BuildCardData` is the same class as [CharacterBuild][prydwen.games.star_rail.models.builds.CharacterBuild]. Importing either name gives the same contract; it does not create a different output format.",
                "",
                "```python",
                "from prydwen.games.star_rail.models import BuildCardData, CharacterBuild",
                "",
                "assert BuildCardData is CharacterBuild",
                "```",
            ]
        )
    return "\n".join(contents)


def on_page_markdown(markdown: str, page: Any, **kwargs: Any) -> str:
    """Expand a single explicit marker without writing generated files to docs/."""
    marker = "<!-- generated-model-reference -->"
    if marker in markdown:
        return markdown.replace(marker, render_page(page.file.src_uri))
    return markdown
