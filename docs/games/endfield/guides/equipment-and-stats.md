# Endfield equipment and stats

Read gear pieces and named sets through a shared catalog. Their stats preserve the source's units and labels rather than calculating an equipped operator's combat totals.

## Read a set and its pieces

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.Endfield() as client:
    choices = await client.list_gear_sets()
    if choices:
        gear_set = await client.gear_set(choices[0].identifier)
        print(gear_set.name, gear_set.total_count)
        for bonus in gear_set.bonuses:
            print(bonus.required_pieces, bonus.passive)
        for piece in gear_set.gears:
            print(piece.identifier, piece.slot, piece.defense)
            for stat in piece.stats:
                print(stat.label, stat.display)
```

`GearSet.total_count` counts catalog pieces belonging to the set.
`GearSetBonus.required_pieces` is the requirement for activating a bonus; these counts answer different questions.
Setless pieces appear in `list_gears()` and are excluded from `list_gear_sets()`.

`gear(..., force_new=True)` and `gear_set(..., force_new=True)` refresh the same gear/set catalog.
The selected entity does not include `source` or `delivery` dataset fields.

## Interpret stat values

| `StatUnit` | Stored value means | Example |
| --- | --- | --- |
| `flat` | Additive amount | `20` means +20. |
| `fraction` | Fractional percentage | `0.211` means 21.1%. |
| `factor` | Multiplier | `1.5` means 1.5×. |
| `number` | Unitless scalar | Interpret with its source label. |

Use `stat.display` when presenting the parsed amount. `raw_value` retains the original text.
An unparsed `value=None` preserves that text instead of implying zero.
Unknown labels remain available even when `stat_id` cannot be mapped.

`Main Attribute` and `Secondary Attribute` are conditional targets. The catalog does not resolve them to an operator's Strength, Agility, Intellect, or Will.
Use `target` to preserve this distinction.

## Weapons and recommendation references

`list_weapons()` discovers names and identifiers from the weapon catalog; the client has no public weapon-detail lookup.
Character builds expose `EquipmentRef` values with available weapon metadata and ranked recommendations.
An unresolved catalog join can leave optional metadata unknown while preserving a recommendation's displayed name and image.

Assets contain observed image URLs and metadata. The SDK does not download image content.
See [equipment models](../../../reference/endfield/models/equipment-and-stats.md), [character builds](character-builds.md), and [model serialization](../../../concepts/models-and-serialization.md).
