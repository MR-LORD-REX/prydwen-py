"""Complete kit and material extraction, including conditional client-only skill panels."""

from __future__ import annotations

import math
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import urlsplit

from bs4 import BeautifulSoup, Tag
from pydantic import HttpUrl

from prydwen.core.models import Diagnostic
from prydwen.parsing.assets import absolute_url, image
from prydwen.parsing.document import Document, attr, text
from prydwen.parsing.embedded import mapping

from ..identity import NanokaIndex
from ..models.common import CharacterStats
from ..models.sections import (
    CharacterProfile,
    LevelStats,
    MaterialGroup,
    MaterialRequirement,
    ProfileFact,
    ProfileSkill,
    ProfileUpgrade,
    SkillEffect,
    SkillGroup,
    SkillLevel,
)
from .content import content
from .references import References, observed_asset, source_icon, source_objects

_LEVEL_MULTIPLIERS = {
    20: (1.95, 2.35),
    30: (2.85, 3.25),
    40: (3.75, 4.15),
    50: (4.65, 5.05),
    60: (5.55, 5.95),
    70: (6.45, 6.85),
    80: (7.35, 7.35),
}


def _level_stats(base: dict[str, float], stats: CharacterStats, document: Document) -> list[LevelStats]:
    """Reproduce the audited source slider schedule and validate it against the displayed maximum."""
    if not {"hp_base", "atk_base", "def_base", "speed_base"} <= base.keys():
        return []
    steps = [
        (1, False),
        *[(level, ascended) for level in (20, 30, 40, 50, 60, 70) for ascended in (False, True)],
        (80, True),
    ]
    levels = []
    for level, ascended in steps:
        multiplier = _LEVEL_MULTIPLIERS.get(level, (1, 1))[int(ascended)]
        cap = 20 if level == 1 else level + 10 if ascended and level < 80 else level
        levels.append(
            LevelStats(
                level=level,
                ascended=ascended,
                label=f"{level}/{cap}",
                stats=CharacterStats(
                    hp=math.floor(base["hp_base"] * multiplier),
                    atk=math.floor(base["atk_base"] * multiplier),
                    defence=math.floor(base["def_base"] * multiplier),
                    speed=int(base["speed_base"]),
                ),
            )
        )
    if levels[-1].stats != stats:
        document.diagnostics.append(
            Diagnostic(
                code="level_scaling_mismatch",
                message="Source slider scaling conflicts with the displayed maximum; derived levels were omitted",
                field_path="profile.levels",
            )
        )
        return []
    return levels


def _break_value(raw: object) -> str:
    """Match the source's displayed toughness units, which divide catalog values by three."""
    try:
        number = float(str(raw))
    except (TypeError, ValueError):
        return "-"
    return str(math.floor(number / 3 + 0.5)) if math.isfinite(number) else "-"


def _skill(record: dict[str, Any], document: Document, fallback: ProfileSkill | None = None) -> ProfileSkill:
    """Store full source templates and every level vector, independently of the selected slider."""
    description = record.get("html")
    body = BeautifulSoup(description, "lxml") if isinstance(description, str) else None
    return ProfileSkill(
        source_id=str(record["skillId"]),
        kind=str(record["eyebrow"]),
        name=str(record["title"]),
        effect=record.get("effectText") or None,
        icon=observed_asset(record.get("iconUrl"), document.url) or (fallback.icon if fallback else None),
        default_level=record.get("defaultLevel"),
        max_level=record.get("maxLevel"),
        levels=[
            SkillLevel(level=index + 1, parameters=parameters)
            for index, parameters in enumerate(record.get("params") or [])
        ],
        description_template=record.get("description") or None,
        description=content(body, document) if body else (fallback.description if fallback else []),
        energy_cost=record.get("ultCost"),
        energy_generation=str(record["energyGen"]) if record.get("energyGen") not in {None, ""} else None,
        toughness_damage=_break_value(record.get("breakPrimary")),
        toughness_damage_secondary=_break_value(record["breakSecondary"])
        if record.get("breakSecondary") not in {None, ""}
        else None,
        source_toughness_damage=str(record["breakPrimary"])
        if record.get("breakPrimary") not in {None, ""}
        else None,
        source_toughness_damage_secondary=str(record["breakSecondary"])
        if record.get("breakSecondary") not in {None, ""}
        else None,
        extra_effects=[
            SkillEffect(name=str(effect["name"]), description=str(effect.get("desc") or "") or None)
            for effect in record.get("extraEffects") or []
        ],
    )


def parse_profile(document: Document, nanoka: NanokaIndex, stats: CharacterStats) -> CharacterProfile:
    """Map every published profile group and all embedded ally variants into explicit records."""
    references = References(document, nanoka)
    objects = list(source_objects(document.records))
    cards = {str(row["skillId"]): row for row in objects if {"skillId", "title", "eyebrow"} <= row.keys()}
    groups = []
    for section in document.soup.select("#profile .hsr-skills-section"):
        skills = []
        for node in section.select(".hsr-skill-card"):
            icon = image(node.select_one(".hsr-kit-icon"), document.url)
            identifier = PurePosixPath(urlsplit(str(icon.url)).path).stem if icon else None
            fallback = ProfileSkill(
                source_id=identifier,
                kind=text(node.select_one(".talent-type")),
                name=text(node.select_one("h3")),
                icon=source_icon(node.select_one(".hsr-kit-icon"), document),
                description=content(node.select_one(".kit-description"), document),
            )
            record = cards.get(identifier or "") or next(
                (
                    row
                    for row in cards.values()
                    if row["title"] == fallback.name and row["eyebrow"] == fallback.kind
                ),
                None,
            )
            skills.append(_skill(record, document, fallback) if record else fallback)
        groups.append(
            SkillGroup(
                key=str(section.get("id") or "skills"), title=text(section.select_one("h2")), skills=skills
            )
        )
    seen_allies = set()
    for row in objects:
        if not {"ally", "label", "cards"} <= row.keys() or row["ally"] in seen_allies:
            continue
        seen_allies.add(row["ally"])
        groups.append(
            SkillGroup(
                key=f"ally:{row['ally']}",
                title=str(row["label"]),
                ally=references.character(str(row["ally"]), str(row["label"]), row.get("iconUrl")),
                skills=[_skill(card, document) for card in row["cards"]],
            )
        )
    materials = []
    for group in document.soup.select("#profile .material-group"):
        requirements = []
        for material_row in group.select(".material-row"):
            quantity = text(material_row.select_one(".material-quantity"))
            numeric = quantity.replace(",", "")
            requirements.append(
                MaterialRequirement(
                    name=text(material_row.select_one(".material-name")),
                    quantity=int(numeric) if numeric.isdecimal() else None,
                    quantity_text=quantity,
                    obtained_from=text(material_row.select_one(".material-source")) or None,
                    icon=source_icon(material_row.select_one("img"), document),
                )
            )
        materials.append(
            MaterialGroup(
                title=text(group.select_one("h3")),
                note=text(group.select_one(".material-intro")) or None,
                materials=requirements,
            )
        )

    def upgrade(node: Tag, kind: str) -> ProfileUpgrade:
        return ProfileUpgrade(
            kind="trace" if kind == "trace" else "eidolon",
            name=text(node.select_one("h3")),
            label=text(node.select_one(".mini-label, .talent-type")) or None,
            icon=source_icon(node.select_one(".hsr-kit-icon"), document),
            description=content(node.select_one(".kit-description"), document),
        )

    base = mapping(
        document.records, lambda row: isinstance(row.get("stats"), dict) and "hp_base" in row["stats"]
    )
    if cards or base or seen_allies:
        document.used_embedded = True
    base_stats = (
        {key: value for key, value in base["stats"].items() if isinstance(value, (float, int))}
        if base
        else {}
    )
    return CharacterProfile(
        level_label=text(document.soup.select_one(".level-output strong")) or None,
        facts=[
            ProfileFact(label=text(node.select_one("em")), value=text(node.select_one("strong")))
            for node in document.soup.select(".hero-profile-data > span")
        ],
        overview=content(document.soup.select_one(".overview-cms-intro"), document),
        banner_history_url=HttpUrl(banner_url)
        if (
            banner_url := absolute_url(
                attr(document.soup.select_one(".hero-banner-history a"), "href"), document.url
            )
        )
        else None,
        stats=stats,
        base_stats=base_stats,
        levels=_level_stats(base_stats, stats, document),
        materials=materials,
        skill_groups=groups,
        major_traces=[upgrade(node, "trace") for node in document.soup.select("#hsr-major-traces article")],
        eidolons=[upgrade(node, "eidolon") for node in document.soup.select("#hsr-eidolons article")],
        gallery=[
            link for node in document.soup.select("#hsr-gallery img") if (link := image(node, document.url))
        ],
    )
