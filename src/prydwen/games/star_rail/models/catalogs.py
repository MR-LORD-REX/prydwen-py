"""Characters, Light Cones, relic sets, and their detail-page relationships."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, HttpUrl, computed_field

from prydwen.core.models import EntityAssets, Model, SourceInfo

from .common import AssetRef, CharacterIdentity, CharacterStats, StarRailDataset


class Character(CharacterIdentity):
    """One catalog character form, with identity fields from ``CharacterIdentity``.

    Attributes:
        is_released: Source release flag, or ``None`` when not supplied. This is
            recorded metadata rather than a release-date calculation.
        is_upcoming: Whether the source marks this form as upcoming; ``None``
            means that the metadata is unavailable.
        is_new: Source new-character marker, or ``None`` when unavailable.
        tier_ratings: Unmodified source rating dictionaries. Their keys and
            condition labels follow Prydwen's catalog rather than a fixed SDK
            rating schema; an empty list means none were recorded.
    """

    is_released: bool | None = None
    is_upcoming: bool | None = None
    is_new: bool | None = None
    tier_ratings: list[dict[str, Any]] = Field(default_factory=list)


class AllCharacters(StarRailDataset):
    """Character index with provenance inherited from ``StarRailDataset``.

    Attributes:
        characters: Catalog entries in source order, including separate
            Trailblazer Paths and March 7th forms instead of merging names.
        total_count: Computed number of form records in ``characters``.
    """

    characters: list[Character]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the source character count."""
        return len(self.characters)


class EquipmentRef(Model):
    """Equipment identity shared by Light Cone and relic-set records.

    Attributes:
        identifier: Discovered Prydwen page slug accepted by detail lookups.
        name: Source display name of the Light Cone or equipment set.
        page_url: Canonical detail URL discovered from the source catalog.
        official_id: Official numeric equipment or set ID resolved from live
            Nanoka data, or ``None`` when no unique match is available.
        source_id: Prydwen's internal record ID, independent of ``official_id``.
        assets: Image URLs observed in Prydwen's catalog or detail page.
        asset: Nanoka asset reference resolved through the official identity,
            or ``None`` when unresolved; separate from the observed ``assets``.
    """

    identifier: str
    name: str
    page_url: HttpUrl
    official_id: int | None = None
    source_id: str | None = None
    assets: EntityAssets = Field(default_factory=EntityAssets)
    asset: AssetRef | None = None


class LightConeRef(EquipmentRef):
    """Light Cone summary with identity and artwork from ``EquipmentRef``.

    Light Cones are equippable items that provide base stats and a passive
    effect associated with a combat Path; full effects require a detail record.

    Attributes:
        rarity: Source star rarity from 3 to 5, or ``None`` when unavailable.
        path: Combat Path associated with the Light Cone's passive effect,
            such as Erudition; ``None`` when the index does not supply it.
    """

    rarity: int | None = Field(default=None, ge=3, le=5)
    path: str | None = None


class AllLightCones(StarRailDataset):
    """Light Cone index with metadata inherited from ``StarRailDataset``.

    Attributes:
        light_cones: Summaries in source order. These identify detail pages;
            they do not contain the complete passive effects or stat blocks.
        total_count: Computed number of Light Cone summaries in this result.
    """

    light_cones: list[LightConeRef]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the source Light Cone count."""
        return len(self.light_cones)


class RelicSetRef(EquipmentRef):
    """A set identity with lookup and artwork fields from ``EquipmentRef``.

    Attributes:
        kind: ``relic`` for a Cavern Relic set used in the Head, Hands, Body,
            and Feet slots, or ``planar`` for a Planar Ornament set used in the
            Planar Sphere and Link Rope slots. The record represents the set,
            rather than an individual equipped piece or its random substats.
    """

    kind: Literal["relic", "planar"]


class AllRelicSets(StarRailDataset):
    """Shared relic index with provenance from ``StarRailDataset``.

    Attributes:
        relic_sets: Cavern Relic and Planar Ornament set summaries in source
            order. Public list methods filter this shared index by ``kind``.
        total_count: Computed combined number of set records in this result.
    """

    relic_sets: list[RelicSetRef]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the combined set count."""
        return len(self.relic_sets)


class CharacterUsage(CharacterIdentity):
    """A gear recommendation with character identity from ``CharacterIdentity``.

    Attributes:
        specialist: Whether Prydwen marks the recommendation as specialist or
            conditional. This flag is not an equipment usage rate or a measure
            of how many players use the item.
    """

    specialist: bool = False


class UsedByCharacters(StarRailDataset):
    """Recommendation API response with ``StarRailDataset`` provenance.

    Attributes:
        characters: Recommended forms in API response order, retaining
            specialist flags. An empty list is a valid published response,
            rather than a request to infer recommendations from other pages.
    """

    characters: list[CharacterUsage]


class LightConeEffect(Model):
    """Source Light Cone passive effect without selecting an upgrade rank.

    Attributes:
        name: Passive effect heading, or ``None`` when no name is extracted.
        description: Whitespace-normalized effect prose, preserving source
            sequences such as ``12/14/16/18/20%`` for Superimposition ranks S1
            through S5. Superimposition upgrades a Light Cone's passive effect.
        highlights: Distinct emphasized phrases and values in source order,
            retained separately for renderers after HTML formatting is removed.
    """

    name: str | None = None
    description: str
    highlights: list[str] = Field(default_factory=list)


class LightCone(LightConeRef, StarRailDataset):
    """Light Cone detail with ``LightConeRef`` identity and dataset provenance.

    Attributes:
        level: Level associated with the source stat heading, normally maximum
            level 80; ``None`` if the heading does not expose a level.
        stats: Base HP, ATK, and DEF at the displayed level, without calculating
            the passive effect's stat changes or a wearer's combat stats.
        effects: Passive effect blocks in source order, including every
            displayed Superimposition value and emphasis marker.
        obtained_from: Acquisition labels shown by the source, such as
            ``Nameless Glory``; an empty list means no labels were extracted.
        used_by: Explicit recommendations returned by the page's public API,
            including specialist conditions. An empty list is valid.
        used_by_source: Provenance of the separately fetched recommendation
            response, distinct from the primary detail-page ``source``.
    """

    level: int | None = None
    stats: CharacterStats
    effects: list[LightConeEffect]
    obtained_from: list[str] = Field(default_factory=list)
    used_by: list[CharacterUsage] = Field(default_factory=list)
    used_by_source: SourceInfo | None = None


class SetBonus(Model):
    """One equipment set effect at a specified matching-piece threshold.

    Attributes:
        pieces: Number of pieces from this set required to activate the effect:
            2 or 4 for Cavern Relics, and 2 for Planar Ornaments.
        description: Whitespace-normalized source effect prose, preserving
            gameplay conditions rather than calculating their combat outcome.
        highlights: Distinct source-emphasized values or phrases in source order.
    """

    pieces: Literal[2, 4]
    description: str
    highlights: list[str] = Field(default_factory=list)


class RelicSet(RelicSetRef, StarRailDataset):
    """Set detail with ``RelicSetRef`` identity and dataset provenance.

    Attributes:
        bonuses: Source effects ordered by piece threshold: 2 then 4 for a
            Cavern Relic set, or only 2 for a Planar Ornament set.
        used_by: Recommended character forms from the explicit public API,
            preserving specialist flags; an empty response remains empty.
        used_by_source: Provenance of the separately fetched recommendations,
            or ``None`` when not attached to a manually constructed record.
    """

    bonuses: list[SetBonus]
    used_by: list[CharacterUsage] = Field(default_factory=list)
    used_by_source: SourceInfo | None = None
