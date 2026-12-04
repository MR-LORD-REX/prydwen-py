"""Three mode projections over one complete source tier-list dataset."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, computed_field

from prydwen.core.models import Model

from .common import CharacterIdentity, StarRailDataset

GameMode = Literal["MOC", "PF", "AS"]


class RoleHeader(Model):
    """A role column in source order."""

    key: str
    name: str


class TierCharacter(CharacterIdentity):
    """A specific role/form placement, retaining eidolons, tags, and movement marks."""

    eidolon: str = ""
    tags: list[str] = Field(default_factory=list)
    marks: list[str] = Field(default_factory=list)

    @property
    def icon_url(self) -> str:
        """Return the resolved artwork URL expected by existing tier renderers."""
        return str(self.icon.source_url) if self.icon and self.icon.source_url else ""

    @property
    def url(self) -> str:
        """Return the character's Prydwen page."""
        return str(self.source_url)


class TierRole(RoleHeader):
    """One tier's character placements for a role."""

    characters: list[TierCharacter] = Field(default_factory=list)


class Tier(Model):
    """The exact source tier label and role columns, including empty columns."""

    name: str
    key: str
    roles: list[TierRole]


class TierGroup(Model):
    """Source groupings such as Apex and Meta."""

    key: str
    name: str
    tiers: list[Tier]


class TierList(Model):
    """One mode's tier list, compatible with HSR Cards' group/role layout."""

    mode: str
    mode_key: str
    roles: list[RoleHeader]
    groups: list[TierGroup]
    updated: str | None = None

    @computed_field
    @property
    def tiers(self) -> list[Tier]:
        """Return tiers in their original group order."""
        return [tier for group in self.groups for tier in group.tiers]


class TierLists(StarRailDataset):
    """All modes parsed together so mode methods share a single persistent cache."""

    moc: TierList | None = None
    pf: TierList | None = None
    as_: TierList | None = None


class ModeTierList(TierList, StarRailDataset):
    """A public mode projection with the complete dataset's provenance and delivery metadata."""
