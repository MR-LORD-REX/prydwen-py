---
description: Generated constructor and every public data method for Arknights Endfield.
---

# Endfield client

Use `async with Prydwen.Endfield() as client:` for every data operation.
Construction performs no data requests. The client context is used once, and injected
transports remain caller-owned. [Choose a method by task](../../games/endfield/index.md)
or start with the [quickstart](../../getting-started/endfield-quickstart.md).

`force_new=True` refreshes the selected resource. Character-build refreshes do not
refresh discovery indexes. See [caching and refresh](../../concepts/caching-and-refresh.md).
Methods returning a dataset include source provenance; a plain list or selected equipment
entity has its own return shape.

::: prydwen.games.endfield.client.EndfieldClient
    options:
      heading_level: 2
      show_root_full_path: false
      merge_init_into_class: true
      members: []
      show_bases: false

## Discovery

List methods return names and exact source identifiers. These identifiers are accepted by
the matching implemented detail operation; `list_characters()` can feed `character_build()`.
Gear names can repeat, while identifiers remain distinct.

::: prydwen.games.endfield.client.EndfieldClient.list_characters
    options:
      heading_level: 3

::: prydwen.games.endfield.client.EndfieldClient.list_weapons
    options:
      heading_level: 3

::: prydwen.games.endfield.client.EndfieldClient.list_gears
    options:
      heading_level: 3

::: prydwen.games.endfield.client.EndfieldClient.list_gear_sets
    options:
      heading_level: 3

## Characters and builds

Read [character builds](../../games/endfield/guides/character-builds.md) for concise output,
availability, recommendations, teams, and rotations.

::: prydwen.games.endfield.client.EndfieldClient.characters
    options:
      heading_level: 3

::: prydwen.games.endfield.client.EndfieldClient.character_build
    options:
      heading_level: 3

## Equipment

Gear and gear-set lookups use one shared catalog. Their returned entities do not acquire
dataset provenance automatically. See [equipment and stats](../../games/endfield/guides/equipment-and-stats.md).

::: prydwen.games.endfield.client.EndfieldClient.gear
    options:
      heading_level: 3

::: prydwen.games.endfield.client.EndfieldClient.gear_set
    options:
      heading_level: 3

## Banners and codes

Read [banners and codes](../../games/endfield/guides/banners-and-codes.md) for regional
timing and unknown expiry behavior.

::: prydwen.games.endfield.client.EndfieldClient.banners
    options:
      heading_level: 3

::: prydwen.games.endfield.client.EndfieldClient.current_banners
    options:
      heading_level: 3

::: prydwen.games.endfield.client.EndfieldClient.upcoming_banners
    options:
      heading_level: 3

::: prydwen.games.endfield.client.EndfieldClient.redeem_codes
    options:
      heading_level: 3

## Tiers and teams

Source role buckets and ordered team alternatives are preserved. See [tiers and teams](../../games/endfield/guides/tiers-and-teams.md).

::: prydwen.games.endfield.client.EndfieldClient.tier_list
    options:
      heading_level: 3

::: prydwen.games.endfield.client.EndfieldClient.team_tier_list
    options:
      heading_level: 3
