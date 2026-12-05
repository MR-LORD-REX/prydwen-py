"""Identity joins shared by pure Star Rail catalog and detail parsers."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin, urlsplit

from bs4 import Tag
from pydantic import HttpUrl

from prydwen.core.models import Diagnostic
from prydwen.exceptions import UpstreamSchemaError
from prydwen.parsing.document import Document, attr, text

from ..identity import NanokaIndex, clean_text
from ..models.common import CharacterIdentity
from .references import observed_asset


def ensure_unique(values: list[str], label: str) -> None:
    """Reject conflicting source identities rather than silently deduplicating them."""
    if len(values) != len(set(values)):
        raise UpstreamSchemaError(f"Duplicate {label} identities")


def source_slug(url: str, folder: str) -> str:
    """Accept only a discovered canonical Star Rail entity URL."""
    parsed = urlsplit(url)
    prefix = f"/star-rail/{folder}/"
    slug = parsed.path.removeprefix(prefix).rstrip("/")
    if (
        parsed.scheme != "https"
        or parsed.netloc != "www.prydwen.gg"
        or not parsed.path.startswith(prefix)
        or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
    ):
        raise UpstreamSchemaError(f"Unexpected {folder} URL: {url}")
    return slug


def character_identity(record: dict[str, Any], nanoka: NanokaIndex, document: Document) -> CharacterIdentity:
    """Resolve a source form before considering its potentially reused display name."""
    slug, name = str(record["slug"]), str(record["name"])
    official = nanoka.character_id(slug=slug)
    if official is None:
        official = nanoka.character_id(name=name)
    if official is None:
        document.diagnostics.append(
            Diagnostic(
                code="official_id_unresolved",
                message=f"No unique live Nanoka identity for {name}",
                record_key=slug,
            )
        )
    aliases = [slug]
    if slug.startswith("trailblazer-"):
        aliases.append("Trailblazer")
    elif official is not None:
        live_name = clean_text(nanoka.characters[official].get("en"))
        if live_name:
            aliases.append(live_name)
    return CharacterIdentity(
        name=name,
        slug=slug,
        source_url=HttpUrl(f"https://www.prydwen.gg/star-rail/characters/{slug}"),
        rarity=int(record["rarity"]) if record.get("rarity") else None,
        element=str(record.get("element") or "Unknown"),
        path=str(record.get("path") or "Unknown"),
        nanoka_id=official,
        alternate_ids=nanoka.alternate_character_ids(official),
        source_id=str(record["id"]) if record.get("id") else None,
        source_unit_id=str(record["unitId"]) if record.get("unitId") else None,
        aliases=list(dict.fromkeys(aliases)),
        icon=observed_asset(record.get("smallImage"), document.url)
        or (nanoka.character_icon(official) if official is not None else None),
        round_icon=nanoka.character_round_icon(official) if official is not None else None,
        drawcard=observed_asset(record.get("cardImage"), document.url)
        or (nanoka.character_drawcard(official) if official is not None else None),
        element_icon=nanoka.element_asset(record.get("element")),
        path_icon=nanoka.path_asset(record.get("path")),
    )


def anchor_record(anchor: Tag, document: Document) -> dict[str, Any]:
    """Read the minimum visible identity when optional embedded metadata is absent."""
    href = attr(anchor, "href") or ""
    url = urljoin(document.url, href)
    name = text(anchor.select_one(".emp-name")) or attr(anchor, "aria-label") or ""
    if not name:
        raise UpstreamSchemaError("Catalog entry has no visible name")
    return {"slug": urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1], "name": name}


def highlights(node: Tag) -> list[str]:
    """Preserve source emphasis alongside normalized prose."""
    return list(dict.fromkeys(text(child) for child in node.select("strong, b, em") if text(child)))
