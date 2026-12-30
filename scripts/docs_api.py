"""Canonical documentation inventory and offline model-contract extraction.

Page ownership lives here; signatures, fields, defaults, and descriptions remain
in Python source. Importing the inventory never constructs or opens a client.
"""

from __future__ import annotations

import importlib
import inspect
import re
import sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from types import ModuleType
from typing import Any, get_args, get_type_hints

from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


@dataclass(frozen=True)
class ModelPage:
    """Stable page ownership for one or more model modules."""

    path: str
    title: str
    modules: tuple[str, ...]
    names: tuple[str, ...] = ()


SHARED = "prydwen.core.models"
EF = "prydwen.games.endfield.models"
HSR = "prydwen.games.star_rail.models"

MODEL_PAGES = (
    ModelPage("reference/shared-models.md", "Shared models", (SHARED,)),
    ModelPage(
        "reference/endfield/models/identities-and-characters.md",
        "Endfield · Characters",
        (f"{EF}.common", f"{EF}.characters"),
    ),
    ModelPage("reference/endfield/models/builds.md", "Endfield · Character builds", (f"{EF}.builds",)),
    ModelPage(
        "reference/endfield/models/equipment-and-stats.md",
        "Endfield · Equipment and stats",
        (f"{EF}.gear", f"{EF}.weapons", f"{EF}.stats"),
    ),
    ModelPage(
        "reference/endfield/models/banners-and-codes.md",
        "Endfield · Banners and codes",
        (f"{EF}.banners", f"{EF}.codes"),
    ),
    ModelPage(
        "reference/endfield/models/tiers-and-teams.md",
        "Endfield · Tiers and teams",
        (f"{EF}.tiers", f"{EF}.teams"),
    ),
    ModelPage(
        "reference/star-rail/models/identities-and-assets.md",
        "Star Rail · Identities and assets",
        (f"{HSR}.common",),
    ),
    ModelPage(
        "reference/star-rail/models/catalogs-and-equipment.md",
        "Star Rail · Catalogs and equipment",
        (f"{HSR}.catalogs",),
    ),
    ModelPage(
        "reference/star-rail/models/builds-and-recommendations.md",
        "Star Rail · Builds and recommendations",
        (f"{HSR}.builds",),
    ),
    ModelPage(
        "reference/star-rail/models/content.md",
        "Star Rail · Source content",
        (f"{HSR}.sections",),
        ("ContentNode", "PageSection", "GuideEntity"),
    ),
    ModelPage(
        "reference/star-rail/models/profiles-and-skills.md",
        "Star Rail · Profiles and skills",
        (f"{HSR}.sections",),
        (
            "SkillLevel",
            "SkillEffect",
            "ProfileSkill",
            "SkillGroup",
            "ProfileUpgrade",
            "MaterialRequirement",
            "MaterialGroup",
            "LevelStats",
            "PriorityEntry",
            "SourcePriority",
            "ProfileFact",
            "CharacterProfile",
        ),
    ),
    ModelPage(
        "reference/star-rail/models/analytics-and-teams.md",
        "Star Rail · Analytics and teams",
        (f"{HSR}.sections",),
        (
            "ObservedValue",
            "PartnerUsage",
            "ModeAnalytics",
            "EquipmentUsagePart",
            "EquipmentUsage",
            "StatUsage",
            "SlotUsage",
            "EidolonUsage",
            "CharacterAnalytics",
            "TeamMeasurement",
        ),
    ),
    ModelPage(
        "reference/star-rail/models/banners-and-codes.md",
        "Star Rail · Banners and codes",
        (f"{HSR}.banners", f"{HSR}.codes"),
    ),
    ModelPage("reference/star-rail/models/tiers.md", "Star Rail · Tier lists", (f"{HSR}.tiers",)),
)

# Explicit public methods make additions visible to the coverage check and to
# reviewers choosing the corresponding capability-map entry.
CLIENTS = {
    "prydwen.games.endfield.client.EndfieldClient": (
        "reference/endfield/client.md",
        (
            "list_characters",
            "list_weapons",
            "list_gears",
            "list_gear_sets",
            "characters",
            "character_build",
            "gear",
            "gear_set",
            "banners",
            "current_banners",
            "upcoming_banners",
            "redeem_codes",
            "tier_list",
            "team_tier_list",
        ),
    ),
    "prydwen.games.star_rail.client.StarRailClient": (
        "reference/star-rail/client.md",
        (
            "characters",
            "list_characters",
            "get_character",
            "character_build",
            "light_cones",
            "list_light_cones",
            "get_light_cone",
            "list_relics",
            "list_planars",
            "get_relic",
            "get_planar",
            "moc_tierlist",
            "pf_tierlist",
            "as_tierlist",
            "banners",
            "current_banners",
            "upcoming_banners",
            "redeem_codes",
        ),
    ),
}

ALIASES = {f"{HSR}.builds.BuildCardData": f"{HSR}.builds.CharacterBuild"}


def resolve(path: str) -> Any:
    """Resolve a fully qualified object without executing any data operations."""
    module, _, name = path.rpartition(".")
    return getattr(importlib.import_module(module), name)


def qualified(obj: type[Any]) -> str:
    return f"{obj.__module__}.{obj.__qualname__}"


def local_models(module: ModuleType) -> list[type[Any]]:
    """Return source-order domain models and enums, excluding re-exports."""
    return [
        obj
        for name, obj in vars(module).items()
        if not name.startswith("_")
        and inspect.isclass(obj)
        and obj.__module__ == module.__name__
        and obj.__name__ == name
        and issubclass(obj, (BaseModel, Enum))
    ]


def page_models(page: ModelPage) -> list[type[Any]]:
    return [
        obj
        for module in page.modules
        for obj in local_models(importlib.import_module(module))
        if not page.names or obj.__name__ in page.names
    ]


def model_registry() -> dict[type[Any], ModelPage]:
    registry: dict[type[Any], ModelPage] = {}
    for page in MODEL_PAGES:
        for obj in page_models(page):
            if obj in registry:
                raise ValueError(f"Duplicate canonical reference: {qualified(obj)}")
            registry[obj] = page
    return registry


def section_docs(doc: str, section: str) -> dict[str, str]:
    """Read named entries in a Google-style docstring section."""
    result: dict[str, str] = {}
    active = False
    current: str | None = None
    for line in inspect.cleandoc(doc).splitlines():
        if line == f"{section}:":
            active = True
            current = None
            continue
        if not active:
            continue
        if line and not line[0].isspace():
            active = False
            continue
        match = re.match(r"^    ([A-Za-z_]\w*)(?:\s*\([^)]*\))?:\s*(.*)", line)
        if match:
            current = match.group(1)
            result[current] = match.group(2)
        elif current and line.strip():
            result[current] += " " + line.strip()
    return result


def attribute_docs(cls: type[Any]) -> dict[str, str]:
    """Read semantic Attributes entries, including inherited domain contracts."""
    result: dict[str, str] = {}
    for base in reversed(cls.__mro__):
        if not base.__module__.startswith("prydwen."):
            continue
        result.update(section_docs(base.__doc__ or "", "Attributes"))
    return result


def public_properties(cls: type[Any]) -> dict[str, property]:
    """Domain properties only; never include BaseModel implementation helpers."""
    result = {}
    for base in reversed(cls.__mro__):
        if base.__module__.startswith("prydwen."):
            result.update(
                {
                    name: value
                    for name, value in vars(base).items()
                    if not name.startswith("_") and isinstance(value, property)
                }
            )
    return result


def public_model_methods(cls: type[Any]) -> dict[str, Any]:
    return {
        name: value
        for base in reversed(cls.__mro__)
        if base.__module__.startswith("prydwen.")
        for name, value in vars(base).items()
        if not name.startswith("_") and inspect.isfunction(value)
    }


def annotation_models(annotation: Any) -> set[type[Any]]:
    """Unwrap containers and unions while preserving model identity."""
    if inspect.isclass(annotation) and annotation.__module__.startswith("prydwen."):
        if issubclass(annotation, (BaseModel, Enum)):
            return {annotation}
    found: set[type[Any]] = set()
    for argument in get_args(annotation):
        found.update(annotation_models(argument))
    return found


def exposed_models() -> set[type[Any]]:
    """Follow client returns, exports, inherited fields and custom properties."""
    pending: list[type[Any]] = []
    for client_path, (_, methods) in CLIENTS.items():
        client = resolve(client_path)
        for name in methods:
            pending.extend(annotation_models(get_type_hints(getattr(client, name)).get("return")))
    for module_path in (SHARED, EF, HSR):
        module = importlib.import_module(module_path)
        for name in getattr(module, "__all__", vars(module)):
            obj = getattr(module, name)
            if (
                inspect.isclass(obj)
                and obj.__module__.startswith("prydwen.")
                and issubclass(obj, (BaseModel, Enum))
            ):
                pending.append(obj)
    found: set[type[Any]] = set()
    while pending:
        obj = pending.pop()
        if obj in found:
            continue
        found.add(obj)
        if issubclass(obj, BaseModel):
            for field in obj.model_fields.values():
                pending.extend(annotation_models(field.annotation))
            for field in obj.model_computed_fields.values():
                pending.extend(annotation_models(field.return_type))
            for prop in public_properties(obj).values():
                if prop.fget:
                    pending.extend(annotation_models(get_type_hints(prop.fget).get("return")))
            for method in public_model_methods(obj).values():
                pending.extend(annotation_models(get_type_hints(method).get("return")))
    return found


def public_import(cls: type[Any]) -> str:
    """Prefer an actual supported package export, retaining defining modules."""
    for module_path in (EF, HSR):
        module = importlib.import_module(module_path)
        if cls.__name__ in module.__all__ and getattr(module, cls.__name__) is cls:
            return f"from {module_path} import {cls.__name__}"
    return f"from {cls.__module__} import {cls.__name__}"
