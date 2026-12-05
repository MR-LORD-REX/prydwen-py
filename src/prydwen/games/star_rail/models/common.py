"""Shared Star Rail identities and renderer asset references."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import Field, HttpUrl, computed_field

from prydwen.core.models import Dataset, Model, SourceInfo


class NanokaSource(Model):
    """The live catalog version and exact JSON documents used for enrichment."""

    version: str
    sources: list[SourceInfo] = Field(default_factory=list)


class StarRailDataset(Dataset):
    """Prydwen data with separate provenance for Nanoka identity enrichment."""

    nanoka: NanokaSource | None = None


class AssetRef(Model):
    """A reusable observed asset or optional Nanoka fallback, identified by its provider.

    For Nanoka, ``ref`` is the stable SDK key (``character:1415``, ``lightcone:23037``,
    ``relic:122``, ``element:ice``, ``path:erudition``, ``skill:1401:Normal``,
    ``stat:CriticalChance``). ``relative_path`` is the path below Nanoka's
    ``assets/hsr/`` root and is what cards use to load the cached local file.
    Prydwen references use the observed CDN host/path as their key and keep
    that exact URL in ``source_url``. Filenames are never guessed or rewritten.
    """

    ref: str
    provider: Literal["nanoka", "prydwen"] = "nanoka"
    relative_path: str
    local_name: str
    source_url: HttpUrl | None = None


class ReviewStatus(StrEnum):
    """Distinguish draft, reviewed, and previously supported approved builds."""

    DRAFT = "draft"
    REVIEWED = "reviewed"
    APPROVED = "approved"


class ReviewInfo(Model):
    """Record review status, reviewer identity, timestamp, and optional review notes."""

    status: ReviewStatus = ReviewStatus.DRAFT
    reviewer: str | None = None
    reviewed_at: datetime | None = None
    note: str | None = None


class CharacterIdentity(Model):
    """Preserve source character identity, publication metadata, and resolved artwork references."""

    name: str
    slug: str
    title: str | None = None
    rarity: int | None = Field(default=None, ge=1, le=5)
    element: str
    path: str
    version: str | None = None
    last_updated: str | None = None
    description: str | None = None
    source_url: HttpUrl
    nanoka_id: int | None = None
    alternate_ids: list[int] = Field(default_factory=list)
    source_id: str | None = None
    source_unit_id: str | None = None
    aliases: list[str] = Field(default_factory=list)

    @computed_field
    @property
    def official_id(self) -> int | None:
        """Return the official game ID, independently of Prydwen's source keys."""
        return self.nanoka_id

    @property
    def identifier(self) -> str:
        """Return this form's Prydwen slug."""
        return self.slug

    @property
    def page_url(self) -> HttpUrl:
        """Return the observed Prydwen character page."""
        return self.source_url

    icon: AssetRef | None = None
    round_icon: AssetRef | None = None
    drawcard: AssetRef | None = None
    element_icon: AssetRef | None = None
    path_icon: AssetRef | None = None


class CharacterStats(Model):
    """Store source base HP, attack, defence, and speed; unavailable values remain None."""

    hp: int | None = None
    atk: int | None = None
    defence: int | None = None
    speed: int | None = None


class Identifier(Model):
    """A source name and slug, with an optional official ID accepted by lookups."""

    name: str
    identifier: str
    official_id: int | None = None
    alternate_ids: list[int] = Field(default_factory=list)
