"""Gear pieces and set bonuses with distinct source identities."""

from pydantic import computed_field

from prydwen.core.models import Dataset, EntityAssets, Model

from .stats import StatValue


class Gear(Model):
    """A gear piece whose identity is independent of its display name.

    Attributes:
        identifier: Source slug or marked ``local-`` fallback key; distinct
            pieces may share a displayed name.
        source_id: Numeric Prydwen catalog ID, or None without embedded metadata.
        name: Displayed piece name.
        slot: Displayed equipment category, such as Armor, Gloves, or Kit.
        level: Level shown for this catalog piece, or None when absent.
        defense: Integer DEF contribution displayed for this piece.
        stats: Additional displayed Gear Attributes in source order, retaining
            unresolved Main/Secondary Attribute targets and unknown labels.
        set_identifier: Identifier of the associated GearSet, or None for a
            piece without a displayed set membership.
        assets: Observed piece images, normally the catalog icon.
    """

    identifier: str
    source_id: int | None = None
    name: str
    slot: str
    level: int | None = None
    defense: int
    stats: list[StatValue]
    set_identifier: str | None = None
    assets: EntityAssets


class GearSetBonus(Model):
    """A set bonus activated by the displayed piece requirement.

    Attributes:
        required_pieces: Number of pieces from the set required, such as the 3
            in a source ``3-PC`` heading.
        stats: Explicit structured stat bonuses available in source metadata.
        passive: Plain-text conditional or passive effect of the set bonus.
    """

    required_pieces: int
    stats: list[StatValue]
    passive: str


class GearSet(Model):
    """Set metadata and the catalog pieces belonging to that set.

    Attributes:
        identifier: Normalized source set code, or normalized set name when the
            source code is unavailable.
        name: Displayed gear-set name.
        source_code: Original embedded set code, or None without that metadata.
        bonuses: Piece-count requirements and their associated stats/effects.
        gears: Member gear pieces in their catalog order; duplicate names remain
            separate when they identify different source records.
        total_count: Number of catalog pieces in ``gears``, not the piece count
            required to activate a bonus.
    """

    identifier: str
    name: str
    source_code: str | None = None
    bonuses: list[GearSetBonus]
    gears: list[Gear]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the number of pieces in this set."""
        return len(self.gears)


class AllGear(Dataset):
    """The shared gear catalog with Dataset provenance and diagnostics.

    Attributes:
        gears: Individual gear records in source order.
        gear_sets: Sets in first-observed membership order, with their bonuses
            and associated pieces.
    """

    gears: list[Gear]
    gear_sets: list[GearSet]
