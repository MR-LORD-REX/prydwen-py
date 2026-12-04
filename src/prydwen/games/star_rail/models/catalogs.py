"""Characters, Light Cones, relic sets, and their detail-page relationships."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, HttpUrl, computed_field

from prydwen.core.models import EntityAssets, Model, SourceInfo

from .common import AssetRef, CharacterIdentity, CharacterStats, StarRailDataset


class Character(CharacterIdentity):
    """One Prydwen character form, enriched with its live official identity."""

    is_released: bool | None = None
    is_upcoming: bool | None = None
    is_new: bool | None = None
    tier_ratings: list[dict[str, Any]] = Field(default_factory=list)


class AllCharacters(StarRailDataset):
    """Character index order, including distinct Trailblazer and March forms."""

    characters: list[Character]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the source character count."""
        return len(self.characters)


class EquipmentRef(Model):
    """Keep the source slug and internal ID separate from the official game ID."""

    identifier: str
    name: str
    page_url: HttpUrl
    official_id: int | None = None
    source_id: str | None = None
    assets: EntityAssets = Field(default_factory=EntityAssets)
    asset: AssetRef | None = None


class LightConeRef(EquipmentRef):
    """A Light Cone summary from the Prydwen index."""

    rarity: int | None = Field(default=None, ge=3, le=5)
    path: str | None = None


class AllLightCones(StarRailDataset):
    """Light Cone summaries; complete effects come from individual detail pages."""

    light_cones: list[LightConeRef]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the source Light Cone count."""
        return len(self.light_cones)


class RelicSetRef(EquipmentRef):
    """One Cavern Relic or Planar Ornament set, with its own official set ID."""

    kind: Literal["relic", "planar"]


class AllRelicSets(StarRailDataset):
    """The shared index behind separate relic and planar list methods."""

    relic_sets: list[RelicSetRef]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the combined set count."""
        return len(self.relic_sets)


class CharacterUsage(CharacterIdentity):
    """A source recommendation; specialist conditions must remain visible to renderers."""

    specialist: bool = False


class UsedByCharacters(StarRailDataset):
    """A detail page's public, explicitly fetched recommendation response."""

    characters: list[CharacterUsage]


class LightConeEffect(Model):
    """Exact effect prose, including all source superimposition values and emphasis."""

    name: str | None = None
    description: str
    highlights: list[str] = Field(default_factory=list)


class LightCone(LightConeRef, StarRailDataset):
    """Basic info, maximum-level stats, effects, and Prydwen's recommended characters."""

    level: int | None = None
    stats: CharacterStats
    effects: list[LightConeEffect]
    obtained_from: list[str] = Field(default_factory=list)
    used_by: list[CharacterUsage] = Field(default_factory=list)
    used_by_source: SourceInfo | None = None


class SetBonus(Model):
    """A two- or four-piece bonus, retaining the exact source wording."""

    pieces: Literal[2, 4]
    description: str
    highlights: list[str] = Field(default_factory=list)


class RelicSet(RelicSetRef, StarRailDataset):
    """A Cavern Relic or Planar Ornament detail page and its recommendations."""

    bonuses: list[SetBonus]
    used_by: list[CharacterUsage] = Field(default_factory=list)
    used_by_source: SourceInfo | None = None
