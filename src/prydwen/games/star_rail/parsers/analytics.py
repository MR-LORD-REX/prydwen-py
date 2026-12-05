"""Observed character usage with separate source scopes and explicit missing values."""

from __future__ import annotations

import re
from typing import Literal

from bs4 import Tag

from prydwen.core.models import Diagnostic
from prydwen.parsing.document import Document, attr, text
from prydwen.parsing.embedded import mapping

from ..identity import NanokaIndex
from ..models.sections import (
    CharacterAnalytics,
    EidolonUsage,
    EquipmentUsage,
    EquipmentUsagePart,
    ModeAnalytics,
    PartnerUsage,
    SlotUsage,
    StatUsage,
)
from .references import References, observation, source_icon

MODES: tuple[tuple[Literal["moc", "pf", "as", "aa"], str], ...] = (
    ("moc", "Memory of Chaos"),
    ("pf", "Pure Fiction"),
    ("as", "Apocalyptic Shadow"),
    ("aa", "Anomaly Arbitration"),
)


def parse_analytics(document: Document, nanoka: NanokaIndex) -> CharacterAnalytics:
    """Read all partner modes from Flight and aggregate gear distributions from their own cards."""
    root = document.soup.select_one("#analytics")
    if root is None:
        return CharacterAnalytics(unavailable_reason="Analytics section not published")
    unavailable = root.select_one(".hsr-analytics-flow > .hsr-analytics-none")
    references = References(document, nanoka)
    phases = text(root.select_one(".hsr-analytics-phases"))
    split = text(root.select_one("#hsr-analytics-sample-split"))
    sample = re.search(r"[\d,]+", text(root.select_one(".hsr-analytics-sample")))
    payload = mapping(
        document.records,
        lambda row: (
            isinstance(row.get("modes"), list)
            and any(isinstance(mode, dict) and "partners" in mode for mode in row["modes"])
        ),
    )
    partners = {mode["key"]: mode for mode in payload["modes"]} if payload else {}
    if payload:
        document.used_embedded = True
    elif root.select_one(".hsr-analytics-partners"):
        document.diagnostics.append(
            Diagnostic(
                code="partner_modes_unavailable",
                message="Only the rendered partner mode is available; hidden modes were not inferred",
                field_path="analytics.modes",
            )
        )
        selected = text(root.select_one(".hsr-analytics-partners .option.selected"))
        for key, label in MODES:
            if selected == label:
                partners[key] = {
                    "partners": [
                        {
                            "slug": (attr(row.select_one("a"), "href") or "").rstrip("/").split("/")[-1],
                            "usage": text(row.select_one("strong")),
                        }
                        for row in root.select(".hsr-analytics-partner")
                    ]
                }
    modes = []
    for key, label in MODES:
        phase = re.search(
            rf"{re.escape(label)}\s*\((.*?)\)(?=,\s*(?:Memory|Pure|Apocalyptic|Anomaly)|$)", phases
        )
        count = re.search(rf"{re.escape(label)}\s+([\d,]+)", split)
        mode = partners.get(key)
        if phase is None and count is None and mode is None:
            continue
        modes.append(
            ModeAnalytics(
                mode=key,
                label=label,
                phase=phase[1] if phase else None,
                sample_size=int(count[1].replace(",", "")) if count else None,
                partners=[
                    PartnerUsage(
                        character=references.character(row["slug"]), usage=observation(str(row["usage"]))
                    )
                    for row in mode["partners"]
                ]
                if mode is not None
                else None,
            )
        )

    def equipment(card: Tag, cone: bool = False) -> list[EquipmentUsage]:
        observations = []
        for row in card.select(".hsr-usage-row"):
            parts = []
            if cone:
                name = text(row.select_one(".hsr-usage-name"))
                if name:
                    parts.append(
                        EquipmentUsagePart(item=references.gear(name, cone=True, node=row.select_one("img")))
                    )
            else:
                for item in row.select(".hsr-usage-set"):
                    name = text(item.select_one(".hsr-name"))
                    label = text(item.select_one(".hsr-usage-piece")) or None
                    pieces = re.search(r"[24]", label or "")
                    if name:
                        parts.append(
                            EquipmentUsagePart(
                                item=references.gear(name, node=item.select_one("img")),
                                pieces=int(pieces[0]) if pieces else None,
                                label=label,
                            )
                        )
            for flex in row.select(".hsr-usage-flex"):
                label = text(flex)
                pieces = re.search(r"([24])\s*[- ]?\s*(?:PC|Piece)", label, re.I)
                parts.append(
                    EquipmentUsagePart(flex=True, label=label, pieces=int(pieces[1]) if pieces else None)
                )
            observations.append(
                EquipmentUsage(
                    items=parts,
                    usage=observation(text(row.select_one(":scope > strong"))),
                    label=text(row.select_one(".hsr-usage-flex")) or None,
                )
            )
        return observations

    cones: list[EquipmentUsage] = []
    relics: list[EquipmentUsage] = []
    planar: list[EquipmentUsage] = []
    for card in root.select(".hsr-analytics-card"):
        if "hsr-analytics-cones" in card.get("class", []):
            cones.extend(equipment(card, True))
        elif card.select_one(".hsr-usage-set, .hsr-usage-flex"):
            title = text(card.select_one("h3")).casefold()
            (planar if "planetary" in title or "planar" in title else relics).extend(equipment(card))
    stats = [
        SlotUsage(
            slot=text(card.select_one(".mini-label")),
            icon=source_icon(card.select_one(".hsr-main-stat-title img"), document),
            stats=[
                StatUsage(
                    stat=text(row.select_one(".hsr-stat")),
                    icon=source_icon(row.select_one("img"), document),
                    usage=observation(text(row.select_one("strong"))),
                )
                for row in card.select(".hsr-stat-row")
            ],
        )
        for card in root.select(".hsr-main-stat-card")
    ]
    eidolons = []
    for tile in root.select(".hsr-analytics-eidolon-tile"):
        label = text(tile.select_one("span"))
        match = re.fullmatch(r"E([0-6])", label)
        if match:
            eidolons.append(
                EidolonUsage(
                    level=int(match[1]),
                    usage=observation(text(tile.select_one("strong"))),
                    icon=source_icon(tile.select_one("img"), document),
                )
            )
    return CharacterAnalytics(
        available=unavailable is None,
        unavailable_reason=text(unavailable) if unavailable is not None else None,
        sample_size=int(sample[0].replace(",", "")) if sample else None,
        modes=modes,
        light_cones=cones,
        relic_sets=relics,
        planar_sets=planar,
        main_stats=stats,
        eidolons=eidolons,
    )
