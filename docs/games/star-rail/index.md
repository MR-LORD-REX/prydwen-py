# Honkai: Star Rail

Read Prydwen character guides, Light Cone and relic details, mode rankings, banners, and redeem codes.
The client joins source identities to Nanoka's live catalogs while preserving character forms and separate enrichment provenance.

Start with the [Star Rail quickstart](../../getting-started/star-rail-quickstart.md) for a complete runnable example.
Inside an async function, resolve a summary like this:

```python
from prydwen import Prydwen

async with Prydwen.StarRail() as client:
    character = await client.get_character("acheron")
    print(character.name, character.official_id, character.path)
```

## Find an operation

| Task | Method | Result | Guide |
| --- | --- | --- | --- |
| Read all character-form summaries | `characters()` | `AllCharacters` | [Identities and forms](guides/identities-and-forms.md) |
| Discover character identities | `list_characters()` | `list[Identifier]` | [Identities and forms](guides/identities-and-forms.md) |
| Resolve a summary | `get_character(identifier)` | `Character` | [Identities and forms](guides/identities-and-forms.md) |
| Read a complete guide | `character_build(identifier)` | `CharacterBuild` | [Character builds](guides/character-builds.md) |
| Read Light Cone summaries | `light_cones()` | `AllLightCones` | [Equipment](guides/light-cones-and-relics.md) |
| Discover Light Cones | `list_light_cones()` | `list[Identifier]` | [Equipment](guides/light-cones-and-relics.md) |
| Read a Light Cone's details | `get_light_cone(identifier)` | `LightCone` | [Equipment](guides/light-cones-and-relics.md) |
| Discover Cavern Relic sets | `list_relics()` | `list[Identifier]` | [Equipment](guides/light-cones-and-relics.md) |
| Discover Planar Ornament sets | `list_planars()` | `list[Identifier]` | [Equipment](guides/light-cones-and-relics.md) |
| Read a Cavern Relic set | `get_relic(identifier)` | `RelicSet` | [Equipment](guides/light-cones-and-relics.md) |
| Read a Planar Ornament set | `get_planar(identifier)` | `RelicSet` | [Equipment](guides/light-cones-and-relics.md) |
| Read Memory of Chaos tiers | `moc_tierlist()` | `ModeTierList` | [Analytics and teams](guides/analytics-and-teams.md) |
| Read Pure Fiction tiers | `pf_tierlist()` | `ModeTierList` | [Analytics and teams](guides/analytics-and-teams.md) |
| Read Apocalyptic Shadow tiers | `as_tierlist()` | `ModeTierList` | [Analytics and teams](guides/analytics-and-teams.md) |
| Read all banner groups | `banners()` | `AllBanners` | [Banners and codes](guides/banners-and-codes.md) |
| Select current regional banners | `current_banners()` | `AllBanners` | [Banners and codes](guides/banners-and-codes.md) |
| Select upcoming and teased banners | `upcoming_banners()` | `AllBanners` | [Banners and codes](guides/banners-and-codes.md) |
| Read source-listed active codes | `redeem_codes()` | `RedeemCodes` | [Banners and codes](guides/banners-and-codes.md) |

See the [Star Rail client reference](../../reference/star-rail/client.md) for signatures and linked return types.

## Understand the guide's sections

Character builds keep [profiles and conditional skills](guides/profiles-and-skills.md), recommendations, sampled analytics, and editorial teams in separate fields.
Use those distinctions when presenting a ranking or choosing an equipment option.
[Review metadata](guides/review-metadata.md) records a local maintainer review independently of Prydwen's source ratings.

Official IDs and fallback assets can remain unresolved. The `nanoka` field records enrichment provenance separately from the primary Prydwen `source`.
Accessing a nested model or asset reference does not fetch another page or download its image.
Read the shared [lifecycle](../../concepts/clients-and-lifecycle.md), [cache](../../concepts/caching-and-refresh.md), and [serialization](../../concepts/models-and-serialization.md) concepts for application integration.
