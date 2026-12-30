"""Declared banner groups and regional schedules without silent date fixes."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, HttpUrl, computed_field

from prydwen.core.models import AssetLink, Model

from .common import StarRailDataset

BannerType = Literal["character", "light_cone", "both"]
Region = Literal["asia", "eu", "na"]
TemporalStatus = Literal["current", "upcoming", "ended", "unknown"]


class BannerSchedule(Model):
    """Original regional Warp-banner times and their chronology validity.

    Warps are Star Rail's character and Light Cone recruitment banners. Source
    timestamps retain their explicit offsets; no server timezone is invented.

    Attributes:
        region: Server-region key: ``asia``, ``eu`` for Europe, or ``na`` for
            North America; each banner retains all three regional schedules.
        raw_start: Original regional start timestamp, or ``None`` if absent.
        raw_end: Original regional end timestamp, or ``None`` if absent.
        starts_at: Parsed timezone-aware start, or ``None`` when absent,
            malformed, or missing a timezone offset; ``raw_start`` is retained.
        ends_at: Parsed timezone-aware end with the same missing/invalid rules
            as ``starts_at``. It is an exclusive bound during status checks.
        end_unannounced: Whether the source explicitly marks this region's
            end as unannounced; it does not invent an end date or override one.
        is_valid: Whether supplied timestamps parse with offsets and, when
            both exist, the end is later than the start. Missing timestamps
            alone do not make a schedule invalid or prove it is current.
    """

    region: Region
    raw_start: str | None
    raw_end: str | None
    starts_at: AwareDatetime | None
    ends_at: AwareDatetime | None
    end_unannounced: bool
    is_valid: bool

    def status(self, at: datetime) -> TemporalStatus:
        """Evaluate the source schedule at an explicit instant.

        Args:
            at: Timezone-aware instant at which to evaluate the schedule.

        Returns:
            ``upcoming`` before a known start, ``ended`` at or after a known
            end, or ``current`` within a known start/end interval. Invalid or
            insufficiently bounded schedules return ``unknown``; this does
            not replace the banner's declared source ``section``.

        Raises:
            ValueError: If ``at`` is not timezone-aware.
        """
        if at.tzinfo is None or at.utcoffset() is None:
            raise ValueError("at must be timezone-aware")
        if not self.is_valid:
            return "unknown"
        if self.starts_at is not None and at < self.starts_at:
            return "upcoming"
        if self.ends_at is not None and at >= self.ends_at:
            return "ended"
        if self.starts_at is not None and self.ends_at is not None:
            return "current"
        return "unknown"


class FeaturedEntity(Model):
    """A source link to a banner's featured character or Light Cone.

    Attributes:
        name: Display text of the source featured-entity link.
        url: Resolved source link, which can lead to a specific entity page
            or a catalog search rather than always to a detail page.
        official_id: Character or Light Cone ID resolved from live Nanoka
            data, or ``None`` when the link cannot be joined unambiguously.
    """

    name: str
    url: HttpUrl
    official_id: int | None = None


class BannerChip(Model):
    """A source information chip, such as a character's Path or element.

    Attributes:
        label: Displayed chip text, such as Elation or Quantum.
        description: Source tooltip explaining the chip, such as
            ``Path: Elation``; ``None`` when no tooltip is supplied.
        icon: Observed chip image and its source metadata, if present;
            the SDK does not download the image.
    """

    label: str
    description: str | None = None
    icon: AssetLink | None = None


class Banner(Model):
    """One source Warp-banner card with its declared grouping and schedules.

    Attributes:
        identifier: Parser-generated banner key based on source category,
            artwork or name, regional timestamps, and a duplicate ordinal.
            It distinguishes repeated or unnamed cards, not an official Warp ID.
        name: Source banner title or featured-character display name.
        banner_type: Source category with ``weapon`` normalized to
            ``light_cone``; normally ``character`` or ``light_cone``.
            Unrecognized source categories are retained as strings.
        section: Declared source grouping, such as ``current``, ``upcoming``,
            or ``teased``; separate from the evaluated regional time status.
        patch: Displayed patch or phase label, or ``None`` when unavailable.
        banner_kind: Source banner-kind badge, such as a new or collaboration
            banner label, if provided.
        description: Source explanatory text, including any featured-unit
            conditions; empty if no description was extracted.
        art: Observed banner artwork reference, if available.
        featured: Explicit featured-rate-up links in source order. This list
            reflects those links rather than an inferred full Warp pool.
        chips: Source Path, element, or other information chips in source order.
        schedules: Regional schedules in Asia, Europe, and North America order,
            retaining missing or inconsistent timestamps for inspection.
    """

    identifier: str
    name: str
    banner_type: str
    section: str
    patch: str | None
    banner_kind: str | None
    description: str
    art: AssetLink | None
    featured: list[FeaturedEntity]
    chips: list[BannerChip]
    schedules: list[BannerSchedule]


class AllBanners(StarRailDataset):
    """An ordered banner collection with shared source and Nanoka provenance.

    Attributes:
        banners: Extracted banners in source order after any requested category
            or current/upcoming filter. Declared source groups and regional
            schedule validity remain available on each record.
        total_count: Computed number of records in ``banners`` after filtering.
    """

    banners: list[Banner]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the number of banners after the requested filter."""
        return len(self.banners)
