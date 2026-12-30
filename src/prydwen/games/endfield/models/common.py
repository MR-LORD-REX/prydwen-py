"""Reusable Endfield references with source identifiers."""

from pydantic import Field, HttpUrl

from prydwen.core.models import EntityAssets, Model


class CharacterRef(Model):
    """A character identity observed in a catalog, tier list, or team.

    Attributes:
        identifier: Prydwen page slug accepted by character lookup methods.
        name: Displayed operator name.
        page_url: Absolute URL of the operator's Prydwen guide.
        source_id: Prydwen catalog record ID, when embedded metadata supplies it;
            this is not an official game ID.
        source_unit_id: Separate source ``unitId`` value when published, without
            interpreting it as an official identifier.
        rarity: Published star rarity, or None when the reference omits it.
        element: Published damage element, such as Cryo, or None when absent.
        operator_class: Operator class, such as Striker or Support, when known.
        weapon_type: Weapon category used by this operator, such as Greatsword,
            when known; not a selected equipped weapon item.
        assets: Observed operator images and any associated element images.
    """

    identifier: str
    name: str
    page_url: HttpUrl
    source_id: str | None = None
    source_unit_id: str | None = None
    rarity: int | None = None
    element: str | None = None
    operator_class: str | None = None
    weapon_type: str | None = None
    assets: EntityAssets = Field(default_factory=EntityAssets)
