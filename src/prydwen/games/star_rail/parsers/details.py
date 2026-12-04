"""Read gear details from their own pages and recommendations from the page's public API."""

from __future__ import annotations

import json
import re
from typing import Literal

from prydwen.core.models import EntityAssets
from prydwen.exceptions import UpstreamSchemaError
from prydwen.parsing.assets import image
from prydwen.parsing.document import Document, require, text

from ..identity import NanokaIndex, normalize_name
from ..models.catalogs import (
    CharacterUsage,
    LightCone,
    LightConeEffect,
    LightConeRef,
    RelicSet,
    RelicSetRef,
    SetBonus,
    UsedByCharacters,
)
from ..models.common import CharacterStats
from .common import character_identity, ensure_unique, highlights, source_slug


def parse_used_by(document: Document, *, nanoka: NanokaIndex) -> UsedByCharacters:
    """Validate the response shape, preserving legitimate empty lists and specialist flags."""
    payload = json.loads(document.html)
    rows = payload.get("characters") if isinstance(payload, dict) else None
    if not isinstance(rows, list) or payload.get("success") is False:
        raise UpstreamSchemaError("Prydwen recommendations response has no characters list")
    characters = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("slug") or not row.get("name"):
            raise UpstreamSchemaError("Invalid recommended character identity")
        identity = character_identity(row, nanoka, document)
        characters.append(
            CharacterUsage(**identity.model_dump(round_trip=True), specialist=row.get("specialist", False))
        )
    ensure_unique([character.slug for character in characters], "recommended character")
    return UsedByCharacters(
        source=document.source().model_copy(update={"extraction": "json"}),
        diagnostics=document.diagnostics,
        nanoka=nanoka.provenance,
        characters=characters,
    )


def parse_light_cone(document: Document, *, reference: LightConeRef, used_by: UsedByCharacters) -> LightCone:
    """Require this cone's own detail content instead of reusing index stat/effect summaries."""
    if source_slug(document.url, "light-cones") != reference.identifier:
        raise UpstreamSchemaError("Light Cone detail redirected to a different identity")
    root = document.root(".hsr-light-cone-page")
    if normalize_name(text(require(root, "h1"))) != normalize_name(reference.name):
        raise UpstreamSchemaError("Light Cone detail name conflicts with its catalog")
    stats = {}
    fields = {"HP": "hp", "ATK": "atk", "DEF": "defence"}
    for node in root.select(".hsr-lc-stat"):
        label, value = text(require(node, "dt")), text(require(node, "dd"))
        if label in fields:
            stats[fields[label]] = int(value.replace(",", ""))
    if set(stats) != {"hp", "atk", "defence"}:
        raise UpstreamSchemaError("Light Cone detail is missing required max-level stats")
    effect_nodes = root.select(".hsr-gear-effect-body")
    if not effect_nodes:
        raise UpstreamSchemaError("Light Cone detail is missing its effect")
    effects = [
        LightConeEffect(
            name=(text(node.parent.select_one("h3")) or None) if node.parent is not None else None,
            description=text(node),
            highlights=highlights(node),
        )
        for node in effect_nodes
    ]
    stats_title = root.select_one(".hsr-lc-stats")
    level_match = re.search(
        r"Lv\.\s*(\d+)",
        text(stats_title.parent.select_one("h3")) if stats_title and stats_title.parent is not None else "",
    )
    chips = root.select(".hsr-gear-chip")
    rarity_match = re.fullmatch(r"([3-5])\s*(?:\u2605|[- ]?star)", text(chips[0]), re.I) if chips else None
    path = text(chips[1]) if len(chips) > 1 else ""
    if rarity_match is None or not path:
        raise UpstreamSchemaError("Light Cone detail is missing its rarity or path")
    identity = {
        **reference.model_dump(round_trip=True),
        "name": text(require(root, "h1")),
        "rarity": int(rarity_match[1]),
        "path": path,
    }
    return LightCone(
        **identity,
        source=document.source(),
        diagnostics=[*document.diagnostics, *used_by.diagnostics],
        nanoka=used_by.nanoka,
        stats=CharacterStats(**stats),
        level=int(level_match[1]) if level_match else None,
        effects=effects,
        obtained_from=[text(chip) for chip in chips[2:]],
        used_by=used_by.characters,
        used_by_source=used_by.source,
    ).model_copy(
        update={"assets": EntityAssets(icon=image(root.select_one(".hsr-gear-hero-art img"), document.url))}
    )


def parse_relic_set(document: Document, *, reference: RelicSetRef, used_by: UsedByCharacters) -> RelicSet:
    """Retain the distinct two/four-piece effects and verify relic versus planar identity."""
    if source_slug(document.url, "relic-sets") != reference.identifier:
        raise UpstreamSchemaError("Relic detail redirected to a different identity")
    root = document.root(".hsr-gear-page")
    if normalize_name(text(require(root, "h1"))) != normalize_name(reference.name):
        raise UpstreamSchemaError("Relic detail name conflicts with its catalog")
    label = text(require(root, ".hsr-gear-eyebrow")).casefold()
    expected = "cavern" if reference.kind == "relic" else "planar"
    if expected not in label:
        raise UpstreamSchemaError(f"Unexpected detail set type: {label}")
    bonuses = []
    for node in root.select(".hsr-relic-bonus-card"):
        label = text(require(node, ".hsr-relic-bonus-label"))
        pieces: Literal[2, 4] | None = (
            2 if re.match(r"2\s*-", label) else 4 if re.match(r"4\s*-", label) else None
        )
        if pieces is None:
            raise UpstreamSchemaError(f"Unknown set bonus piece count: {label}")
        body = require(node, ".hsr-relic-bonus-copy")
        bonuses.append(SetBonus(pieces=pieces, description=text(body), highlights=highlights(body)))
    if [bonus.pieces for bonus in bonuses] != ([2, 4] if reference.kind == "relic" else [2]):
        raise UpstreamSchemaError("Relic detail is missing or duplicating a set effect")
    return RelicSet(
        **reference.model_dump(round_trip=True),
        source=document.source(),
        diagnostics=[*document.diagnostics, *used_by.diagnostics],
        nanoka=used_by.nanoka,
        bonuses=bonuses,
        used_by=used_by.characters,
        used_by_source=used_by.source,
    ).model_copy(
        update={"assets": EntityAssets(icon=image(root.select_one(".hsr-gear-hero-art img"), document.url))}
    )
