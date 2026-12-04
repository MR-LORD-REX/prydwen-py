"""Parse visible Prydwen index entries and enrich them using live official identities."""

from __future__ import annotations

from urllib.parse import urljoin

from pydantic import HttpUrl

from prydwen.core.models import Diagnostic, EntityAssets
from prydwen.exceptions import UpstreamSchemaError
from prydwen.parsing.assets import image
from prydwen.parsing.document import Document, attr

from ..identity import NanokaIndex
from ..models.catalogs import AllCharacters, AllLightCones, AllRelicSets, Character, LightConeRef, RelicSetRef
from .common import anchor_record, character_identity, ensure_unique, source_slug


def parse_characters(document: Document, *, nanoka: NanokaIndex) -> AllCharacters:
    """Keep one record per visible source form, including every Trailblazer path."""
    root = document.root(".employees-container.hsr-cards")
    records = document.catalog("characters", {"slug", "name", "rarity"})
    indexed = {record["slug"]: record for record in records or []}
    characters = []
    for anchor in root.select("a[href*='/star-rail/characters/']"):
        if any(
            tag.get_text(strip=True).casefold()
            in {"zzz", "genshin impact", "wuthering waves", "honkai impact"}
            for tag in anchor.select(".tag")
        ):
            continue
        visible = anchor_record(anchor, document)
        source_slug(urljoin(document.url, attr(anchor, "href") or ""), "characters")
        record = indexed.get(visible["slug"], visible)
        if indexed and visible["slug"] not in indexed:
            raise UpstreamSchemaError(f"Missing character metadata: {visible['slug']}")
        identity = character_identity(record, nanoka, document)
        characters.append(
            Character(
                **identity.model_dump(round_trip=True),
                is_released=record.get("isReleased"),
                is_upcoming=record.get("upcoming"),
                is_new=record.get("isNew"),
                tier_ratings=record.get("tierRatings", []),
            )
        )
    if not characters:
        raise UpstreamSchemaError("No Star Rail character entries found")
    ensure_unique([character.slug for character in characters], "character")
    return AllCharacters(
        source=document.source(),
        diagnostics=document.diagnostics,
        nanoka=nanoka.provenance,
        characters=characters,
    )


def parse_light_cones(document: Document, *, nanoka: NanokaIndex) -> AllLightCones:
    """Discover detail URLs and IDs; complete stats and effects use the detail parser."""
    root = document.root(".employees-container.hsr-cards")
    records = document.catalog("lightCones", {"slug", "name"})
    indexed = {record["slug"]: record for record in records or []}
    cones = []
    for anchor in root.select("a[href*='/star-rail/light-cones/']"):
        visible = anchor_record(anchor, document)
        url = urljoin(document.url, attr(anchor, "href") or "")
        slug = source_slug(url, "light-cones")
        record = indexed.get(slug, visible)
        data = record.get("data") or {}
        match = nanoka.light_cone(record["name"])
        rarity = data.get("rarity") or record.get("rarity")
        cones.append(
            LightConeRef(
                identifier=slug,
                name=record["name"],
                page_url=HttpUrl(url),
                official_id=int(match["id"]) if match else None,
                source_id=record.get("id"),
                rarity=int(str(rarity)[0]) if rarity else None,
                path=data.get("path"),
                assets=EntityAssets(
                    icon=image(anchor.select_one(".hsr-list-tile-art img, img"), document.url)
                ),
                asset=nanoka.light_cone_asset(match) if match else None,
            )
        )
        if match is None:
            document.diagnostics.append(
                Diagnostic(code="official_id_unresolved", message=record["name"], record_key=slug)
            )
    if not cones:
        raise UpstreamSchemaError("No Light Cone entries found")
    ensure_unique([cone.identifier for cone in cones], "Light Cone")
    return AllLightCones(
        source=document.source(),
        diagnostics=document.diagnostics,
        nanoka=nanoka.provenance,
        light_cones=cones,
    )


def parse_relic_sets(document: Document, *, nanoka: NanokaIndex) -> AllRelicSets:
    """Use source set types to separate Cavern Relics from Planar Ornaments."""
    records = document.catalog("relicSets", {"slug", "name", "data"})
    indexed = {record["slug"]: record for record in records or []}
    relics = []
    for root in document.soup.select(".employees-container.hsr-cards"):
        for anchor in root.select("a[href*='/star-rail/relic-sets/']"):
            visible = anchor_record(anchor, document)
            url = urljoin(document.url, attr(anchor, "href") or "")
            slug = source_slug(url, "relic-sets")
            record = indexed.get(slug, visible)
            raw_type = (record.get("data") or {}).get("type")
            if raw_type is None:
                raw_type = (
                    "planetary"
                    if anchor.select_one(".hsr-list-tile--planar")
                    else "relic"
                    if anchor.select_one(".hsr-list-tile--cavern")
                    else None
                )
            if raw_type not in {"relic", "planetary"}:
                raise UpstreamSchemaError(f"Unknown relic type for {slug}: {raw_type}")
            match = nanoka.relic(record["name"])
            relics.append(
                RelicSetRef(
                    identifier=slug,
                    name=record["name"],
                    page_url=HttpUrl(url),
                    kind="relic" if raw_type == "relic" else "planar",
                    official_id=int(match["id"]) if match else None,
                    source_id=record.get("id"),
                    assets=EntityAssets(
                        icon=image(anchor.select_one(".hsr-list-tile-art img, img"), document.url)
                    ),
                    asset=nanoka.relic_asset(match) if match else None,
                )
            )
            if match is None:
                document.diagnostics.append(
                    Diagnostic(code="official_id_unresolved", message=record["name"], record_key=slug)
                )
    if not relics:
        raise UpstreamSchemaError("No relic set entries found")
    ensure_unique([relic.identifier for relic in relics], "relic set")
    return AllRelicSets(
        source=document.source(),
        diagnostics=document.diagnostics,
        nanoka=nanoka.provenance,
        relic_sets=relics,
    )
