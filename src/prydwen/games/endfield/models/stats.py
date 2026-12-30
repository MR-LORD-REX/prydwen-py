"""Explicit displayed stat units, preserving unknown labels and values."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from pydantic import computed_field

from prydwen.core.models import Model


class StatUnit(StrEnum):
    """Interpretation of a parsed stat's numeric value.

    Attributes:
        FLAT: An additive amount, displayed without a percentage or multiplier.
        FRACTION: A percentage stored as a fraction; 0.211 represents 21.1%.
        FACTOR: A multiplicative factor, such as 1.5 for a displayed 1.5 times.
        NUMBER: A unitless number for callers that explicitly distinguish it from
            an additive amount.
    """

    FLAT = "flat"
    FRACTION = "fraction"
    FACTOR = "factor"
    NUMBER = "number"


class StatValue(Model):
    """One displayed modifier with its original label and text.

    Main and Secondary Attribute refer to the wearer's designated attributes;
    they are not resolved to Strength, Agility, Intellect, or Will here.

    Attributes:
        key: Normalized label slug suitable for identifying the displayed stat.
        label: Original stat label, such as Critical Rate or Main Attribute.
        value: Parsed finite number; percentages are fractions. None preserves
            an unparsed value through ``raw_value`` instead of implying zero.
        unit: Whether the value is flat, fractional, multiplicative, or unitless.
        raw_value: Original displayed amount, including its sign and unit text.
        stat_id: Known stat-reference ID for the label, or None when unmapped or
            when the target is an unresolved Main or Secondary Attribute.
        target: ``main_attribute`` or ``secondary_attribute`` for conditional
            attribute targets; otherwise ``property``.
        decimal_places: Precision retained for percentage display, capped at 12
            by the parser.
        display: Formatted amount: percentage text, a multiplication sign for a
            factor, or a scalar. Unparsed values retain ``raw_value``.
    """

    key: str
    label: str
    value: Decimal | None
    unit: StatUnit
    raw_value: str
    stat_id: int | None = None
    target: str = "property"
    decimal_places: int = 0

    @computed_field
    @property
    def display(self) -> str:
        """Return deterministic percent text or the source scalar value."""
        if self.value is None:
            return self.raw_value
        if self.unit is StatUnit.FRACTION:
            quantum = Decimal(1).scaleb(-self.decimal_places)
            amount = (self.value * 100).quantize(quantum, rounding=ROUND_HALF_UP)
            return f"{amount:.{self.decimal_places}f}%"
        if self.unit is StatUnit.FACTOR:
            return f"{self.value:g}\u00d7"
        return f"{self.value:g}"


class BoostRank(Model):
    """The displayed boost rank, independently of weapon level.

    Attributes:
        current: Current rank from the source's current/maximum rank label.
        maximum: Maximum rank from that same label.
    """

    current: int
    maximum: int


class StatBoost(Model):
    """One weapon stat boost at the rank shown in the catalog.

    Attributes:
        slot: One-based position among the weapon's stat boosts in source order.
        stat: Stat label, numeric amount, units, and original display text.
        rank: Current/maximum boost rank, or None when no rank is displayed.
    """

    slot: int
    stat: StatValue
    rank: BoostRank | None = None
