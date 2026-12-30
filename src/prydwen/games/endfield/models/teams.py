"""Tiered compositions with ordered alternatives for each teammate slot."""

from pydantic import computed_field

from prydwen.core.models import AssetLink, Dataset, Model

from .common import CharacterRef


class TeamSlot(Model):
    """Source-defined alternatives for one teammate position.

    Attributes:
        position: One-based teammate-group position after the separate core
            group; this is not an in-game formation slot number.
        candidates: Ordered alternatives for this one group, not operators that
            must all be fielded simultaneously.
        role_label: Explicit role label when known; None avoids inventing one.
    """

    position: int
    candidates: list[CharacterRef]
    role_label: str | None = None


class TeamComposition(Model):
    """A core group and independent source-defined teammate groups.

    Attributes:
        identifier: Normalized team name used as the local composition key.
        name: Displayed composition name.
        archetype: Source CSS archetype marker, or None when absent; it is not
            expanded into an inferred gameplay description.
        background: Observed composition background artwork, or None when absent.
        core: Candidates in the first displayed group, retained separately from
            the remaining teammate groups.
        slots: Remaining teammate groups in display order, preserving their
            alternatives without enumerating every possible combination.
    """

    identifier: str
    name: str
    archetype: str | None
    background: AssetLink | None
    core: list[CharacterRef]
    slots: list[TeamSlot]


class TeamTier(Model):
    """One editorial team-ranking row.

    Attributes:
        tier: Tier label with whitespace removed, such as ``T0.5``.
        raw_tier: Source tier label before whitespace normalization.
        teams: Compositions in the source row's order.
    """

    tier: str
    raw_tier: str
    teams: list[TeamComposition]


class TeamTierList(Dataset):
    """Team rankings with Dataset provenance and editorial context.

    Attributes:
        tiers: Team-ranking rows in source order.
        context: Source introduction and ranking assumptions, including the
            evaluated endgame content when stated.
        total_count: Number of compositions across rows, without expanding
            teammate alternatives into additional combinations.
    """

    tiers: list[TeamTier]
    context: str

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the number of compositions, not expanded combinations."""
        return sum(len(tier.teams) for tier in self.tiers)
