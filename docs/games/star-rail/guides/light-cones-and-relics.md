# Light Cones and relic sets

Use catalog discovery for selectors and dedicated detail methods for an item's stats, effects, and recommended characters.
Equipment-set records describe a named set, rather than an individual relic with rolled substats.

## Discover and load a Light Cone

Run this fragment inside an async function:

```python
from prydwen import Prydwen

async with Prydwen.StarRail() as client:
    choices = await client.list_light_cones()
    if choices:
        cone = await client.get_light_cone(choices[0].identifier)
        print(cone.name, cone.level, cone.stats.atk)
        for effect in cone.effects:
            print(effect.name, effect.description)
        for character in cone.used_by:
            print(character.name, character.official_id, character.specialist)
```

`light_cones()` returns summaries with dataset provenance.
`list_light_cones()` projects names, source slugs, and official identities from that index without fetching individual detail pages.
`get_light_cone()` retrieves maximum-level source stats, acquisition labels, and passive effects.
Effect descriptions preserve displayed Superimposition sequences rather than choosing one rank for the caller.

## Choose the set category

| Equipment | Discovery | Detail | Set effects |
| --- | --- | --- | --- |
| Cavern Relics | `list_relics()` | `get_relic(identifier)` | Two- and four-piece bonuses. |
| Planar Ornaments | `list_planars()` | `get_planar(identifier)` | A two-piece bonus. |

The list methods filter one shared set index.
Passing a Planar Ornament identity to `get_relic()`, or a Cavern Relic identity to `get_planar()`, raises `NotFoundError`.
Each lookup accepts a source slug, an unambiguous name, or a resolved official ID.

Inside an active Star Rail client context:

```python
choices = await client.list_planars()
if choices:
    planar = await client.get_planar(choices[0].identifier)
    for bonus in planar.bonuses:
        print(bonus.pieces, bonus.description)
```

## Interpret recommendations and provenance

`used_by` comes from the explicit recommendation endpoint referenced by the source detail component.
Its `specialist` flag describes a conditional recommendation; it is not a usage rate.
An empty published response stays empty.
`used_by_source` records that relationship response separately from the detail page's primary `source`.

Detail `force_new=True` refreshes the selected detail and its recommendation relationship.
The discovery index can remain cached; refresh the relevant list explicitly when an item is newly published.

`assets` contains observed Prydwen images, while `asset` can contain a Nanoka fallback.
For an `AssetRef`, prefer the available `source_url`; provider-relative paths belong to different namespaces and cannot be joined interchangeably to one root.
The SDK does not download these images.

See [catalog and equipment models](../../../reference/star-rail/models/catalogs-and-equipment.md), [identity and asset models](../../../reference/star-rail/models/identities-and-assets.md), and [caching](../../../concepts/caching-and-refresh.md).
