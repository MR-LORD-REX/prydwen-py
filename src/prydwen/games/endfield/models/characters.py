"""Character summaries available from the Endfield index."""

from pydantic import Field, computed_field

from prydwen.core.models import Dataset, Model

from .common import CharacterRef


class SourceTierRating(Model):
    """Uninterpreted rating metadata from the character index.

    Attributes:
        category: Source rating category, such as DPS, rather than a game class.
        rating: Source rating token retained as text without numeric remapping.
        tags: Original rating tags string, empty when not supplied.
        change: Original movement/change marker, empty when not supplied.
        watchlist: Original watchlist marker, empty when not supplied; it is not
            converted to the boolean used by tier-list placements.
    """

    category: str
    rating: str
    tags: str = ""
    change: str = ""
    watchlist: str = ""


class Character(CharacterRef):
    """General operator data extending the identity in CharacterRef.

    Individual build recommendations and skills are retrieved separately with
    ``character_build()``.

    Attributes:
        synergy_tags: Published team or combat synergy labels in source order.
        is_upcoming: Source upcoming-release flag, or None when not published.
        is_new: Source new-character flag, or None when not published.
        tier_ratings: Index rating records in their original category order.
    """

    synergy_tags: list[str] = Field(default_factory=list)
    is_upcoming: bool | None = None
    is_new: bool | None = None
    tier_ratings: list[SourceTierRating] = Field(default_factory=list)


class AllCharacters(Dataset):
    """Operator index with Dataset provenance and diagnostics.

    Attributes:
        characters: Operator summaries in the source index's order, including
            upcoming entries when present.
        total_count: Number of records in ``characters``.
    """

    characters: list[Character]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the number of characters, including upcoming operators."""
        return len(self.characters)
