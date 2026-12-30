"""Weapon catalog data and explicit boost context."""

from pydantic import computed_field

from prydwen.core.models import Dataset, EntityAssets, Model

from .stats import BoostRank, StatBoost


class Weapon(Model):
    """A catalog weapon with the displayed ATK and boost context.

    Attributes:
        identifier: Source slug accepted by lookups, or a marked ``local-`` key
            derived from the observed name and image in DOM-only parsing.
        source_id: Numeric Prydwen catalog ID, or None without embedded metadata.
        name: Displayed weapon name.
        weapon_type: Weapon category, such as Sword or Greatsword.
        rarity: Published star rarity.
        base_attack: Integer Base ATK displayed by the catalog, without a
            separately inferred weapon level or progression formula.
        stat_boosts: Non-passive stat boosts in their displayed order.
        passive: Plain-text Passive Boost description at the displayed rank.
        passive_rank: Displayed passive boost rank, or None when unavailable.
        assets: Observed weapon images, normally the catalog icon.
    """

    identifier: str
    source_id: int | None = None
    name: str
    weapon_type: str
    rarity: int
    base_attack: int
    stat_boosts: list[StatBoost]
    passive: str
    passive_rank: BoostRank | None = None
    assets: EntityAssets


class AllWeapons(Dataset):
    """Weapon catalog with Dataset provenance and diagnostics.

    Attributes:
        weapons: Distinct weapon records in source order.
        total_count: Number of records in ``weapons``.
    """

    weapons: list[Weapon]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the number of distinct weapons."""
        return len(self.weapons)
