---
description: Generated constructor and every public data method for Honkai Star Rail.
---

# Star Rail client

Use `async with Prydwen.StarRail() as client:` for every data operation.
Construction performs no game-data requests. Each context is used once, and injected
transports remain caller-owned. [Choose a method by task](../../games/star-rail/index.md)
or start with the [quickstart](../../getting-started/star-rail-quickstart.md).

Identifiers can be Prydwen slugs, unambiguous names, or supported positive official IDs.
Character forms remain separate. Read [identities and forms](../../games/star-rail/guides/identities-and-forms.md)
and [caching and refresh](../../concepts/caching-and-refresh.md) before choosing refresh scope.

::: prydwen.games.star_rail.client.StarRailClient
    options:
      heading_level: 2
      show_root_full_path: false
      merge_init_into_class: true
      members: []
      show_bases: false

## Characters and builds

`get_character()` selects an index summary; `character_build()` loads the full guide.
Its review overrides write local cached metadata, including on a cache hit. See
[character builds](../../games/star-rail/guides/character-builds.md) and
[review metadata](../../games/star-rail/guides/review-metadata.md).

::: prydwen.games.star_rail.client.StarRailClient.characters
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.list_characters
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.get_character
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.character_build
    options:
      heading_level: 3

## Light cones and relics

Use discovery lists for valid keys; detail methods load stats, effects, set bonuses,
and recommended-character data. See [Light Cones and relics](../../games/star-rail/guides/light-cones-and-relics.md).

::: prydwen.games.star_rail.client.StarRailClient.light_cones
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.list_light_cones
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.get_light_cone
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.list_relics
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.list_planars
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.get_relic
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.get_planar
    options:
      heading_level: 3

## Tier lists

The three methods project one complete source resource. See [analytics and teams](../../games/star-rail/guides/analytics-and-teams.md)
for the distinction between editorial placements and observed usage.

::: prydwen.games.star_rail.client.StarRailClient.moc_tierlist
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.pf_tierlist
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.as_tierlist
    options:
      heading_level: 3

## Banners and codes

See [banners and codes](../../games/star-rail/guides/banners-and-codes.md) for regional
schedule projections and read-time expiry filtering.

::: prydwen.games.star_rail.client.StarRailClient.banners
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.current_banners
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.upcoming_banners
    options:
      heading_level: 3

::: prydwen.games.star_rail.client.StarRailClient.redeem_codes
    options:
      heading_level: 3
