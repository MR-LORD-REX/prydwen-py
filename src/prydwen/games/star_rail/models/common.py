"""Shared Star Rail identities and renderer asset references."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import Field, HttpUrl, computed_field

from prydwen.core.models import Dataset, Model, SourceInfo


class NanokaSource(Model):
    """The live catalog version and documents used for identity enrichment.

    Attributes:
        version: Explicit ``hsr.live`` game version from Nanoka's manifest, such
            as ``4.8``; never inferred from its ``latest`` or beta version.
        sources: Provenance for the manifest followed by the character, Light
            Cone, and relic-set JSON catalogs used for the joins.
    """

    version: str
    sources: list[SourceInfo] = Field(default_factory=list)


class StarRailDataset(Dataset):
    """Prydwen data with separate provenance for Nanoka identity enrichment.

    Inherits primary source, diagnostics, and delivery fields from ``Dataset``.

    Attributes:
        nanoka: Live catalog version and document provenance used for official
            IDs and fallback assets; ``None`` when enrichment was not attached,
            for example for a redeem-code response.
    """

    nanoka: NanokaSource | None = None


class AssetRef(Model):
    """A reusable observed asset or optional Nanoka fallback, identified by its provider.

    These are references for downstream renderers; the SDK does not download
    the images. Paths belong to the named provider and are not interchangeable.

    Attributes:
        ref: Provider-scoped reference key, such as ``character:1415`` for a
            Nanoka character or a host/path namespace for an observed Prydwen URL.
        provider: ``nanoka`` for catalog assets or ``prydwen`` for observed source
            artwork. Selects how the relative path should be interpreted.
        relative_path: Path below Nanoka's ``assets/hsr/`` root, or the namespaced
            host/path for a Prydwen asset; not a local downloaded file.
        local_name: Filename component provided for downstream local storage.
        source_url: Absolute source image URL, or ``None`` when unavailable.
            Prefer this URL to constructing one from a different provider's root.
    """

    ref: str
    provider: Literal["nanoka", "prydwen"] = "nanoka"
    relative_path: str
    local_name: str
    source_url: HttpUrl | None = None


class ReviewStatus(StrEnum):
    """Maintainer review states, independent of Prydwen's gameplay ratings.

    Attributes:
        DRAFT: Build has no completed maintainer review recorded.
        REVIEWED: Maintainer review has been recorded as completed.
        APPROVED: Retained explicit approval state supported by existing reviews.
    """

    DRAFT = "draft"
    REVIEWED = "reviewed"
    APPROVED = "approved"


class ReviewInfo(Model):
    """Maintainer review metadata persisted with a full character guide.

    Attributes:
        status: Recorded review state; ``DRAFT`` unless a review is supplied or
            the client marks it complete.
        reviewer: Caller-supplied reviewer name or identifier, when available.
        reviewed_at: Recorded review timestamp, or ``None`` for an undated review.
        note: Optional free-text maintainer note, independent of source prose.
    """

    status: ReviewStatus = ReviewStatus.DRAFT
    reviewer: str | None = None
    reviewed_at: datetime | None = None
    note: str | None = None


class CharacterIdentity(Model):
    """A specific character form with source and live official identities.

    Paths or other forms remain distinct records even when display names repeat.
    Unresolved official IDs are left unknown rather than filled with source IDs.

    Attributes:
        name: Source display name for this character form.
        slug: Prydwen page slug accepted by character lookups.
        title: Character subtitle or epithet when extracted from the guide.
        rarity: Star rarity from 1 to 5, or ``None`` when unavailable.
        element: Source combat damage element, such as Lightning; ``Unknown``
            when the parser lacks element metadata.
        path: Source combat Path, such as Nihility, describing the character's
            gameplay specialization; ``Unknown`` when unavailable.
        version: Source game-version label associated with the character, when
            present; independent of the package and Nanoka catalog versions.
        last_updated: Unparsed character update label supplied by the source.
        description: Source character description, or ``None`` when unavailable.
        source_url: Canonical Prydwen page URL for this form.
        nanoka_id: Primary official numeric character ID resolved against the
            live Nanoka catalog, or ``None`` when no unique match is found.
        alternate_ids: Additional official IDs for this same source form, such
            as the other Trailblazer gender; does not combine different Paths.
        source_id: Prydwen's internal record ID, distinct from the official ID.
        source_unit_id: Prydwen's internal unit key, when provided; not assumed
            to be an official game ID.
        aliases: Lookup aliases recorded for this form, including its slug and
            available live name. An alias can remain ambiguous across forms.
        icon: Small character artwork, preferring an observed Prydwen image
            and otherwise using a resolved Nanoka reference.
        round_icon: Round Nanoka character icon, when an official ID is known.
        drawcard: Character card artwork, preferring an observed source image.
        element_icon: Reference for the damage-element icon, when resolvable.
        path_icon: Reference for the combat-Path icon, when resolvable.
        official_id: Computed alias for ``nanoka_id`` included in serialization.
        identifier: Read-only lookup alias for ``slug``; not a serialized field.
        page_url: Read-only alias for ``source_url``; not a serialized field.
    """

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
    """Source base stats, without relic, team, or combat-buff calculations.

    Attributes:
        hp: Base health points at the level represented by the source record,
            or ``None`` when not supplied.
        atk: Base attack at the represented level, or ``None`` when unavailable.
        defence: Base DEF at the represented level, or ``None`` when unavailable.
        speed: Base SPD at the represented level, or ``None`` when unavailable.
            Light Cone detail stats do not supply this character-only stat.
    """

    hp: int | None = None
    atk: int | None = None
    defence: int | None = None
    speed: int | None = None


class Identifier(Model):
    """A source name and slug with optional official lookup identities.

    Attributes:
        name: Human-readable Prydwen name, which may repeat across forms.
        identifier: Source slug accepted by the corresponding detail method.
        official_id: Official numeric game ID resolved from live Nanoka data,
            or ``None`` when no unique join is available.
        alternate_ids: Other official IDs accepted for this same entity or form.
    """

    name: str
    identifier: str
    official_id: int | None = None
    alternate_ids: list[int] = Field(default_factory=list)
