"""Extract distinct MOC, PF, and AS rankings while sharing the source page and cache."""

from __future__ import annotations

from typing import Any

from prydwen.exceptions import UpstreamSchemaError
from prydwen.parsing.document import Document, attr, classes, text
from prydwen.parsing.embedded import mapping

from ..identity import NanokaIndex
from ..models.tiers import RoleHeader, Tier, TierCharacter, TierGroup, TierList, TierLists, TierRole
from .common import character_identity

MODES = {"moc": "Memory of Chaos", "pure": "Pure Fiction", "apo": "Apocalyptic Shadow"}
RATINGS = {
    11: ("T0", "t0", "apex"),
    10: ("T0.5", "t05", "apex"),
    9: ("T1", "t1", "meta"),
    8: ("T1.5", "t15", "meta"),
    7: ("T2", "t2", "meta"),
    6: ("T3", "t3", "niche"),
    5: ("T4", "t4", "niche"),
    4: ("T5", "t5", "forgotten"),
}
ROLES = {"dps": "DPS", "debuffer": "Support DPS", "support": "Amplifier", "sustain": "Sustain"}
CATEGORIES = {
    "DPS": "dps",
    "Specialist": "debuffer",
    "Support DPS": "debuffer",
    "Amplifier": "support",
    "Sustain": "sustain",
}
GROUPS = {
    "apex": "Apex Characters",
    "meta": "Meta Characters",
    "niche": "Off-Meta Characters",
    "forgotten": "The Forgotten Ones",
}


def _mode(document: Document, payload: dict[str, Any], mode: str, nanoka: NanokaIndex) -> TierList:
    """Map only published source ratings, preserving distinct placements of the same character."""
    indexed = {row["slug"]: row for row in payload["characters"]}
    buckets: dict[int, dict[str, list[TierCharacter]]] = {
        rating: {role: [] for role in ROLES} for rating in RATINGS
    }
    for row in payload["ratings"]:
        if row.get("show") is False:
            continue
        rating = row.get(f"{mode}_rating")
        if rating is None or rating == 0:
            continue
        if rating not in RATINGS:
            raise UpstreamSchemaError(f"Unknown {mode} rating: {rating}")
        role = CATEGORIES.get(row.get("category", ""))
        record = indexed.get(row["slug"])
        if role is None or record is None:
            raise UpstreamSchemaError(f"Invalid tier-list role or character: {row}")
        identity = character_identity(record, nanoka, document)
        buckets[rating][role].append(
            TierCharacter(
                **identity.model_dump(round_trip=True),
                eidolon="E6" if identity.rarity == 4 or record.get("isSpecialRating") else "E0",
                tags=[value.strip() for value in (row.get(f"{mode}_tags") or "").split(",") if value.strip()],
                marks=[
                    "watchlist" if value.strip() == "watch" else value.strip()
                    for value in (row.get(f"{mode}_marks") or "").split(",")
                    if value.strip()
                ],
            )
        )
    if not any(characters for roles in buckets.values() for characters in roles.values()):
        raise UpstreamSchemaError(f"No published rankings for {mode}")
    groups = [TierGroup(key=key, name=name, tiers=[]) for key, name in GROUPS.items()]
    for rating, (name, key, group_key) in RATINGS.items():
        group = next(group for group in groups if group.key == group_key)
        group.tiers.append(
            Tier(
                name=name,
                key=key,
                roles=[
                    TierRole(key=role, name=label, characters=buckets[rating][role])
                    for role, label in ROLES.items()
                ],
            )
        )
    return TierList(
        mode=MODES[mode],
        mode_key=mode,
        roles=[RoleHeader(key=key, name=name) for key, name in ROLES.items()],
        groups=groups,
    )


def _visible_mode(document: Document, nanoka: NanokaIndex) -> TierList:
    """Support older DOM-only snapshots without substituting them for another mode."""
    root = document.root(".custom-tier-list-hsr")
    selected = document.soup.select_one(".tier-list-switcher .option.selected")
    mode = next((key for key in MODES if selected and key in classes(selected)), "moc")
    groups = []
    for child in root.find_all(recursive=False):
        if "meta-line" in classes(child):
            heading = child.select_one("h5")
            key = next((key for key in GROUPS if heading and key in classes(heading)), "meta")
            groups.append(TierGroup(key=key, name=text(heading) or GROUPS[key], tiers=[]))
        elif "custom-tier" in classes(child):
            if not groups:
                groups.append(TierGroup(key="meta", name=GROUPS["meta"], tiers=[]))
            roles = []
            for column in child.select(".custom-tier-container > .custom-tier-burst"):
                role = next((role for role in ROLES if role in classes(column)), "dps")
                characters = []
                for card in column.select(".avatar-card"):
                    anchor = card.select_one("a[href]")
                    icon = card.select_one(".avatar img, img")
                    slug = (attr(anchor, "href") or "").rstrip("/").rsplit("/", 1)[-1]
                    if not slug:
                        raise UpstreamSchemaError("Tier placement has no character link")
                    identity = character_identity(
                        {"slug": slug, "name": attr(icon, "alt") or slug}, nanoka, document
                    )
                    characters.append(
                        TierCharacter(
                            **identity.model_dump(round_trip=True),
                            eidolon=text(card.select_one(".eidolon")),
                            tags=[text(tag).rstrip(",") for tag in card.select(".single-tag")],
                            marks=[
                                mark
                                for node in card.select(".tier-marks")
                                for mark in classes(node)
                                if mark not in {"tier-marks", "floating-element"}
                            ],
                        )
                    )
                roles.append(TierRole(key=role, name=ROLES[role], characters=characters))
            groups[-1].tiers.append(
                Tier(
                    name=text(child.select_one(".tier-rating")),
                    key=next(
                        (key.removeprefix("tier-") for key in classes(child) if key.startswith("tier-")), ""
                    ),
                    roles=roles,
                )
            )
    if not any(role.characters for group in groups for tier in group.tiers for role in tier.roles):
        raise UpstreamSchemaError("Tier-list source has no character placements")
    return TierList(
        mode=MODES[mode],
        mode_key=mode,
        roles=[RoleHeader(key=key, name=name) for key, name in ROLES.items()],
        groups=groups,
    )


def parse_tiers(document: Document, *, nanoka: NanokaIndex) -> TierLists:
    """Parse every available mode once; missing DOM-only modes remain explicitly unavailable."""
    payload = mapping(
        document.records,
        lambda row: (
            isinstance(row.get("ratings"), list)
            and isinstance(row.get("characters"), list)
            and all(isinstance(character, dict) and "slug" in character for character in row["characters"])
        ),
    )
    if payload is not None:
        modes = {mode: _mode(document, payload, mode, nanoka) for mode in MODES}
        document.used_embedded = True
    else:
        visible = _visible_mode(document, nanoka)
        modes = {visible.mode_key: visible}
    return TierLists(
        source=document.source(),
        diagnostics=document.diagnostics,
        nanoka=nanoka.provenance,
        moc=modes.get("moc"),
        pf=modes.get("pure"),
        as_=modes.get("apo"),
    )
