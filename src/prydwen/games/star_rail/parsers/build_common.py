"""Prydwen build common source extraction without network access."""

from __future__ import annotations

import re
from collections.abc import Iterable

from bs4 import BeautifulSoup, Tag
from pydantic import HttpUrl

from ..identity import NanokaIndex
from ..models import CharacterIdentity, CharacterStats

ELEMENT_LABELS = {
    "physical": "Physical",
    "fire": "Fire",
    "ice": "Ice",
    "thunder": "Lightning",
    "lightning": "Lightning",
    "wind": "Wind",
    "quantum": "Quantum",
    "imaginary": "Imaginary",
}


PATH_LABELS = {
    "destruction": "Destruction",
    "the hunt": "The Hunt",
    "hunt": "The Hunt",
    "erudition": "Erudition",
    "harmony": "Harmony",
    "nihility": "Nihility",
    "preservation": "Preservation",
    "abundance": "Abundance",
    "remembrance": "Remembrance",
    "elation": "Elation",
}


def _text(tag: Tag | None) -> str:
    if tag is None:
        return ""

    text = " ".join(tag.get_text(" ", strip=True).split())
    text = re.sub(r"\(\s*S\s*(\d)\s*\)", r"(S\1)", text, flags=re.I)
    text = re.sub(r"(?<=\d)\s+(?=%)", "", text)
    text = re.sub(r"\+\s+(?=\d)", "+", text)
    text = re.sub(r"\(\s*(\d)\s*-\s*PC\s*\)", r"(\1-PC)", text, flags=re.I)
    return text


def _find_header(soup: Tag, label: str) -> Tag | None:
    target = label.casefold()
    for header in soup.select(".content-header, h1, h2, h3, h6"):
        if _text(header).casefold() == target:
            return header
    for header in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        if _text(header).casefold() == target:
            return header
    return None


def _section_after(header: Tag, stop: Iterable[str]) -> list[Tag]:
    result: list[Tag] = []
    stop_set = {value.casefold() for value in stop}
    for sibling in header.next_siblings:
        if not isinstance(sibling, Tag):
            continue
        if sibling.select_one(".content-header") or sibling.name in {"h1", "h2", "h3", "h6"}:
            heading = _text(sibling.select_one(".content-header") or sibling)
            if heading.casefold() in stop_set:
                break
        result.append(sibling)
    return result


def _identity(soup: BeautifulSoup, slug: str, source_url: str, nanoka: NanokaIndex) -> CharacterIdentity:
    top = soup.select_one("div.character-top") or soup
    h1 = top.select_one("h1")
    name = _text(h1.select_one("strong")) if h1 else ""
    name = name or (_text(h1).split(" BEST BUILD")[0] if h1 else slug.replace("-", " ").title())
    intro = soup.select_one("div.character-intro") or soup.select_one(".char-intro")
    page_text = _text(intro) if intro else ""
    rarity_match = re.search(r"([1-5])\s*(?:\u2605|stars?\b|star\b)", page_text, re.I)
    rarity = int(rarity_match.group(1)) if rarity_match else None
    element_match = re.search(r"from the\s+(.+?)\s+element", page_text, re.I)
    path_match = re.search(r"Path of\s+(.+?)(?:\.|$)", page_text, re.I)
    element = element_match.group(1).strip() if element_match else ""
    path = path_match.group(1).strip() if path_match else ""
    if not element:
        element_tag = top.select_one(
            "strong.Ice, strong.Physical, strong.Fire, strong.Wind, strong.Lightning, strong.Quantum, strong.Imaginary"
        )
        if element_tag:
            element = next((c for c in element_tag.get("class", []) if c.casefold() in ELEMENT_LABELS), "")
    element = ELEMENT_LABELS.get(element.casefold(), element or "Unknown")
    path = PATH_LABELS.get(path.casefold(), path or "Unknown")
    last_updated = None
    for paragraph in top.select("p"):
        text = _text(paragraph)
        if text.casefold().startswith("last updated:"):
            last_updated = text.split(":", 1)[1].strip() or None
            break

    record = nanoka._slug_character(slug) or nanoka.character(name=name)
    identifier = int(record["id"]) if record and record.get("id") else None
    identity = CharacterIdentity(
        name=name,
        slug=slug,
        title=_text(h1.select_one("span.sub")) or None if h1 else None,
        rarity=rarity,
        element=element,
        path=path,
        last_updated=last_updated,
        description=" ".join(_text(p) for p in soup.select("div.character-intro div.char-intro .rte-plain p"))
        or None,
        source_url=HttpUrl(source_url),
        nanoka_id=identifier,
    )
    if identifier is not None:
        identity = identity.model_copy(
            update={
                "icon": nanoka.character_icon(identifier),
                "round_icon": nanoka.character_round_icon(identifier),
                "drawcard": nanoka.character_drawcard(identifier),
            }
        )
    identity = identity.model_copy(
        update={
            "element_icon": nanoka.element_asset(element),
            "path_icon": nanoka.path_asset(path),
            "alternate_ids": nanoka.alternate_character_ids(identifier),
        }
    )
    return identity


def _stats(soup: BeautifulSoup) -> CharacterStats:
    values: dict[str, int] = {}
    block = soup.select_one("div.stats")
    if not block:
        return CharacterStats()
    labels = {"HP": "hp", "ATK": "atk", "DEF": "defence", "Speed": "speed", "SPD": "speed"}
    pending: str | None = None
    for cell in block.find_all(["div", "span", "p"], recursive=True):
        text = _text(cell)
        if text in labels and not any(_text(child) for child in cell.find_all(recursive=False)):
            pending = labels[text]
            continue
        if pending and re.fullmatch(r"\d+", text):
            values[pending] = int(text)
            pending = None
    return CharacterStats(**values)


def _next_character_props(soup: BeautifulSoup, slug: str) -> dict:
    """Locate the matching guide props through the shared bounded Flight decoder."""
    from prydwen.parsing.embedded import inline_records, mapping

    return (
        mapping(
            inline_records(soup),
            lambda row: isinstance(row.get("character"), dict) and row["character"].get("slug") == slug,
        )
        or {}
    )
