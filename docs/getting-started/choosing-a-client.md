# Choose a client

Use `Prydwen.Endfield()` for **Arknights: Endfield** and `Prydwen.StarRail()` for **Honkai: Star Rail**. These are constructor aliases for two independent game clients. Each owns its own context and uses game-specific models.

| Task | Endfield | Star Rail |
| --- | --- | --- |
| Read character summaries | `characters()` | `characters()` |
| Discover character identifiers | `list_characters()` | `list_characters()` |
| Resolve one summary | Select from `characters().characters` | `get_character()` |
| Read a character guide | `character_build()` | `character_build()` |
| Discover equipment | `list_weapons()`, `list_gears()`, `list_gear_sets()` | `list_light_cones()`, `list_relics()`, `list_planars()` |
| Read equipment details | `gear()`, `gear_set()` | `get_light_cone()`, `get_relic()`, `get_planar()` |
| Read tiers | `tier_list()`, `team_tier_list()` | `moc_tierlist()`, `pf_tierlist()`, `as_tierlist()` |
| Read banners and codes | Regional banners and redeem codes | Regional banners and redeem codes |

The full capability maps live in the [Endfield overview](../games/endfield/index.md) and [Star Rail overview](../games/star-rail/index.md).

## Pick the result shape you need

- **Discovery methods** return a plain list of identifiers. Choose these when you need valid lookup keys.
- **Catalog methods** return a dataset with summaries, counts, and provenance. Choose these to browse a collection.
- **Detail methods** resolve equipment or a character summary. These may use a shared catalog or fetch an additional detail page, depending on the method.
- **Build methods** return a character guide with nested recommendations and source availability. Choose these for skills, equipment choices, teams, and analysis.

Inspect each method's actual return type. A plain list or an entity selected from a catalog does not automatically carry the dataset's `source` or `delivery` fields.

## Use the right identity namespace

Endfield requires exact source identifiers discovered from the matching list method. Display names can repeat, particularly for gear pieces.

Star Rail keeps each character form separate and enriches it with official game IDs. Names must resolve to a single entry. Use an exact source slug when a broad name matches multiple forms. Enrichment may be unavailable for an individual record, so an official ID can be `None`.

## Open independent contexts

```python
import asyncio

from prydwen import Prydwen


async def main() -> None:
    async with Prydwen.Endfield() as endfield:
        operators = await endfield.characters()
        print(operators.total_count)

    async with Prydwen.StarRail() as star_rail:
        characters = await star_rail.characters()
        print(characters.total_count)


asyncio.run(main())
```

Start with the [Endfield quickstart](endfield-quickstart.md) or [Star Rail quickstart](star-rail-quickstart.md), then read about [client lifecycle](../concepts/clients-and-lifecycle.md).
