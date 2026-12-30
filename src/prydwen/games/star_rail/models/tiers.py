"""Three mode projections over one complete source tier-list dataset."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, computed_field

from prydwen.core.models import Model

from .common import CharacterIdentity, StarRailDataset

GameMode = Literal["MOC", "PF", "AS"]


class RoleHeader(Model):
    """A column describing a character's function in the tier list.

    Attributes:
        key: Parser role key: ``dps``, ``debuffer``, ``support``, or ``sustain``.
            These are ranking categories, distinct from a character's Path.
        name: Display label, such as DPS, Support DPS, Amplifier, or Sustain.
            The ``debuffer`` key also covers source Specialist placements.
    """

    key: str
    name: str


class TierCharacter(CharacterIdentity):
    """One ranking placement with identity inherited from ``CharacterIdentity``.

    A character can appear in multiple role columns; those placements remain
    separate instead of being deduplicated by name or official ID.

    Attributes:
        eidolon: Ranking investment label such as ``E0`` or ``E6``. Embedded
            parsing assigns E6 to four-star or special-rating entries and E0
            otherwise; legacy DOM parsing retains the displayed label. Eidolons
            are duplicate-character upgrades, and this label describes the
            ranking assumption rather than a user's owned copy. Empty when no
            label is available in a DOM-only record.
        tags: Source gameplay or condition tags, such as Buff or SP-Friendly,
            in source order. SP means the team's shared Skill Points.
        marks: Source ranking annotations such as movement or ``watchlist``;
            embedded ``watch`` marks are normalized to ``watchlist``.
        icon_url: Read-only resolved icon URL as a string, or ``""`` when
            unavailable; not included as a serialized field.
        url: Read-only string form of the character's Prydwen ``source_url``.
    """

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
    """One tier's role column, with its key and name from ``RoleHeader``.

    Attributes:
        characters: Ranked placements in source order for this role and tier.
            An empty list preserves an empty column rather than omitting it.
    """

    characters: list[TierCharacter] = Field(default_factory=list)


class Tier(Model):
    """A ranking band and its role columns, including empty columns.

    Attributes:
        name: Display tier label such as ``T0`` or ``T0.5``; lower numbers denote
            the stronger bands in the published ranking, not a numerical score.
        key: Parser or source CSS key for the tier, such as ``t0`` or ``t05``.
        roles: Role columns in their recorded order, retaining empty columns.
    """

    name: str
    key: str
    roles: list[TierRole]


class TierGroup(Model):
    """A named group of tier bands, such as Apex or Meta.

    Attributes:
        key: Group identifier, such as ``apex``, ``meta``, ``niche``, or
            ``forgotten``.
        name: Human-readable group heading used by the source or parser mapping.
        tiers: Tier bands in group order, not a flattened list of characters.
    """

    key: str
    name: str
    tiers: list[Tier]


class TierList(Model):
    """One endgame mode's ranking in the HSR Cards group-and-role layout.

    Attributes:
        mode: Display mode name: Memory of Chaos, Pure Fiction, or Apocalyptic
            Shadow. Rankings apply to that mode's particular combat objectives.
        mode_key: Source/parser mode key: ``moc``, ``pure``, or ``apo``. These
            differ from the public method abbreviations PF and AS.
        roles: Column headers in parser order, for consistent table rendering.
        groups: Ordered groups containing tier bands and role placements.
        updated: Optional source update label; remains ``None`` when the parser
            does not extract one, rather than using the local fetch date.
        tiers: Computed flattened tier list preserving group and tier order.
    """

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
    """All supported tier modes with provenance from ``StarRailDataset``.

    Attributes:
        moc: Memory of Chaos ranking, or ``None`` when unavailable in the source.
        pf: Pure Fiction ranking, or ``None`` when unavailable in the source.
        as_: Apocalyptic Shadow ranking; the trailing underscore avoids Python's
            ``as`` keyword. ``None`` means the mode was unavailable, for example
            in an older DOM-only capture showing a different selected mode.
    """

    moc: TierList | None = None
    pf: TierList | None = None
    as_: TierList | None = None


class ModeTierList(TierList, StarRailDataset):
    """A public mode projection combining ranking fields and dataset provenance.

    Inherits all ranking attributes from ``TierList`` and source, diagnostics,
    delivery, and Nanoka enrichment attributes from ``StarRailDataset``. It
    projects one mode from the shared cached ``TierLists`` resource.
    """
