"""Declared banner groups and regional schedules without silent date fixes."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, HttpUrl, computed_field

from prydwen.core.models import AssetLink, Dataset, Model

BannerType = Literal["character", "weapon", "both"]
Region = Literal["asia", "eu", "na"]
TemporalStatus = Literal["current", "upcoming", "ended", "unknown"]


class BannerSchedule(Model):
    """Original regional banner times and chronology validity.

    Attributes:
        region: Server region: ``asia``, ``eu``, or ``na``.
        raw_start: Original regional start timestamp, or None when absent.
        raw_end: Original regional end timestamp, or None when absent.
        starts_at: Parsed timezone-aware start, or None when absent or unparseable.
        ends_at: Parsed timezone-aware end, or None when absent or unparseable.
        end_unannounced: Whether the source explicitly marks the end unannounced;
            this flag alone does not establish an active schedule.
        is_valid: Whether supplied timestamps parse and the end, if both bounds
            exist, follows the start. Missing bounds can still yield True;
            ``status()`` returns unknown when activity cannot be established.
    """

    region: Region
    raw_start: str | None
    raw_end: str | None
    starts_at: AwareDatetime | None
    ends_at: AwareDatetime | None
    end_unannounced: bool
    is_valid: bool

    def status(self, at: datetime) -> TemporalStatus:
        """Evaluate a valid schedule at an explicit timezone-aware instant."""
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
    """A featured operator or weapon link observed on a banner.

    Attributes:
        name: Displayed featured entity label.
        url: Actual destination URL; it may be a catalog search rather than an
            individual entity page.
    """

    name: str
    url: HttpUrl


class BannerChip(Model):
    """A labeled element, class, or weapon badge on a banner.

    Attributes:
        label: Visible badge text.
        description: Source tooltip text, or None when absent.
        icon: Observed badge image, or None when absent.
    """

    label: str
    description: str | None = None
    icon: AssetLink | None = None


class Banner(Model):
    """One source banner; its local key is not an official game ID.

    Attributes:
        identifier: Local fingerprint and occurrence key derived from the source
            category, artwork/name, and regional schedule strings.
        name: Displayed banner title.
        banner_type: Source category, normally ``character`` or ``weapon``;
            unknown categories are retained as text.
        section: Source placement such as current or upcoming, kept separately
            from activity calculated from regional dates.
        patch: Displayed version/phase label, or None when absent.
        banner_kind: Source banner-kind label, or None when absent.
        description: Visible banner explanatory text.
        art: Observed banner artwork, or None when absent.
        featured: Featured entity links in source order.
        chips: Displayed informational badges in source order.
        schedules: Independent regional schedules, normally Asia, Europe, and
            North America in that order; invalid dates are retained.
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


class AllBanners(Dataset):
    """Banner result with Dataset provenance and diagnostics.

    Attributes:
        banners: Source-ordered banners remaining after any type, section,
            or regional activity filtering requested by the calling method.
        total_count: Number of records in ``banners`` after filtering.
    """

    banners: list[Banner]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the number of banners after the requested filter."""
        return len(self.banners)
