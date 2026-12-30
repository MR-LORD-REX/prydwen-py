"""Editorial tier placements, preserving forms and empty role buckets."""

from pydantic import computed_field

from prydwen.core.models import Dataset, Model

from .common import CharacterRef


class TierPlacement(Model):
    """One occurrence of an operator in an editorial role column.

    Attributes:
        character: Referenced operator identity.
        tags: Displayed contextual badges in source order.
        form: First displayed tag mentioning a form, or None when absent; this
            does not merge or rewrite the underlying character identity.
        is_new: Whether the placement carries a new-entry badge.
        movement: ``up`` or ``down`` for a source movement badge, otherwise None.
        watchlist: Whether the placement is marked for editorial reassessment.
    """

    character: CharacterRef
    tags: list[str]
    form: str | None
    is_new: bool
    movement: str | None
    watchlist: bool


class TierRole(Model):
    """A displayed role column, including an empty column.

    Attributes:
        role: Source role heading, such as Damage, Enabler, or Buffer.
        placements: Operator occurrences in this role and tier in display order.
    """

    role: str
    placements: list[TierPlacement]


class CharacterTier(Model):
    """One source-ordered character-ranking row.

    Attributes:
        tier: Tier label with whitespace removed.
        raw_tier: Original displayed tier text.
        roles: Role columns in source order, preserving empty columns.
    """

    tier: str
    raw_tier: str
    roles: list[TierRole]


class TierList(Dataset):
    """Character rankings with Dataset provenance and assumptions.

    Attributes:
        tiers: Source-ordered tier rows and their role columns.
        context: Source introductory text and editorial ranking assumptions.
        total_count: Number of placements across all rows/roles; an operator
            appearing in multiple roles or forms is counted more than once.
    """

    tiers: list[CharacterTier]
    context: str

    @computed_field
    @property
    def total_count(self) -> int:
        """Return placement count; one character may have several placements."""
        return sum(len(role.placements) for tier in self.tiers for role in tier.roles)
