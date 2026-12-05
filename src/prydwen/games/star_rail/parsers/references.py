"""Resolve observed Prydwen artwork before optional Nanoka fallbacks."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import urljoin, urlsplit

from bs4 import Tag
from pydantic import HttpUrl

from prydwen.parsing.assets import absolute_url, image
from prydwen.parsing.document import Document
from prydwen.parsing.embedded import collection

from ..identity import NanokaIndex
from ..models.common import AssetRef
from ..models.sections import GuideEntity, ObservedValue


def source_objects(records: list[Any]) -> Iterator[dict[str, Any]]:
    """Walk decoded JSON in source order with the shared decoder's depth and work limits."""
    pending = [(record, 0) for record in reversed(records)]
    visited = 0
    while pending and visited < 100_000:
        value, depth = pending.pop()
        visited += 1
        if depth > 60:
            continue
        if isinstance(value, dict):
            yield value
            pending.extend((child, depth + 1) for child in reversed(list(value.values())))
        elif isinstance(value, list):
            pending.extend((child, depth + 1) for child in reversed(value))


def observed_asset(value: str | None, base: str) -> AssetRef | None:
    """Keep only source-observed web URLs, without guessing a CDN filename."""
    url = absolute_url(value, base)
    if url is None:
        return None
    parsed = urlsplit(url)
    path = parsed.path.lstrip("/")
    return AssetRef(
        ref=f"prydwen:{parsed.netloc}/{path}",
        provider="prydwen",
        relative_path=f"prydwen/{parsed.netloc}/{path}",
        local_name=PurePosixPath(path).name or "image",
        source_url=HttpUrl(url),
    )


def source_icon(node: Tag | None, document: Document, fallback: AssetRef | None = None) -> AssetRef | None:
    """Decode direct/lazy/Next image URLs through the shared image extractor."""
    link = image(node, document.url)
    return observed_asset(str(link.url), document.url) if link else fallback


def observation(value: str, unit: str | None = None) -> ObservedValue:
    """Parse a displayed value without changing unavailable markers or its precision."""
    import re

    raw = value.strip()
    numeric = raw.removesuffix("%").replace(",", "")
    number = float(numeric) if re.fullmatch(r"-?\d+(?:\.\d+)?", numeric) else None
    return ObservedValue(
        display=raw,
        value=number,
        unit="percent"
        if raw.endswith("%")
        else "cycles"
        if unit == "cycles"
        else "score"
        if unit == "score"
        else None,
    )


class References:
    """A per-document source catalog, shared by all members of a parsed section."""

    def __init__(self, document: Document, nanoka: NanokaIndex) -> None:
        self.document = document
        self.nanoka = nanoka
        self.characters = {
            row["slug"]: row for row in collection(document.records, "characters", {"slug", "name"}) or []
        }
        self.cones = {
            row["name"]: row for row in collection(document.records, "lightCones", {"slug", "name"}) or []
        }
        self.sets = {
            row["name"]: row for row in collection(document.records, "relicSets", {"slug", "name"}) or []
        }

    def character(self, slug: str, name: str | None = None, icon: str | None = None) -> GuideEntity:
        """Resolve forms by slug, retaining source portraits even without an official ID."""
        record = self.characters.get(slug, {})
        official = self.nanoka.character_id(slug=slug)
        live = self.nanoka._slug_character(slug)
        live_name = str(live.get("en", "")) if live else ""
        resolved_name = name or record.get("name") or (live_name if live_name != "{NICKNAME}" else "") or slug
        return GuideEntity(
            name=resolved_name,
            slug=slug,
            official_id=official,
            page_url=HttpUrl(urljoin(self.document.url, f"/star-rail/characters/{slug}")),
            icon=observed_asset(icon or record.get("smallImage"), self.document.url)
            or (self.nanoka.character_icon(official) if official is not None else None),
        )

    def gear(self, name: str, *, cone: bool = False, node: Tag | None = None) -> GuideEntity:
        """Keep each equipment reference separate, including members of mixed set rows."""
        record = (self.cones if cone else self.sets).get(name, {})
        official = self.nanoka.light_cone(name) if cone else self.nanoka.relic(name)
        fallback = (
            (self.nanoka.light_cone_asset(official) if cone else self.nanoka.relic_asset(official))
            if official
            else None
        )
        folder = "light-cones" if cone else "relic-sets"
        slug = record.get("slug")
        return GuideEntity(
            name=name,
            slug=slug,
            official_id=int(official["id"]) if official else None,
            page_url=HttpUrl(urljoin(self.document.url, f"/star-rail/{folder}/{slug}")) if slug else None,
            icon=source_icon(node, self.document, fallback),
        )
