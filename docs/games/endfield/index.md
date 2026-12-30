# Arknights: Endfield

Read Prydwen operator guides, equipment catalogs, banners, redeem codes, and editorial rankings through an async client.
Results retain source order, observed assets, and explicit missing-data states.

Start with the [Endfield quickstart](../../getting-started/endfield-quickstart.md) for a complete runnable example.
Inside an async function, a first request looks like this:

```python
from prydwen import Prydwen

async with Prydwen.Endfield() as client:
    operators = await client.list_characters()
    for operator in operators:
        print(operator.identifier, operator.name)
```

## Find an operation

| Task | Method | Result | Guide |
| --- | --- | --- | --- |
| Discover operators | `list_characters()` | `list[Identifier]` | [Identifiers](guides/identities.md) |
| Discover weapons | `list_weapons()` | `list[Identifier]` | [Equipment](guides/equipment-and-stats.md) |
| Discover distinct gear pieces | `list_gears()` | `list[Identifier]` | [Identifiers](guides/identities.md) |
| Discover named gear sets | `list_gear_sets()` | `list[Identifier]` | [Equipment](guides/equipment-and-stats.md) |
| Read operator summaries | `characters()` | `AllCharacters` | [Identifiers](guides/identities.md) |
| Read a full operator guide | `character_build(identifier)` | `CharacterBuild` | [Character builds](guides/character-builds.md) |
| Read one gear piece | `gear(identifier)` | `Gear` | [Equipment](guides/equipment-and-stats.md) |
| Read a set and its pieces | `gear_set(identifier)` | `GearSet` | [Equipment](guides/equipment-and-stats.md) |
| Read all source banner groups | `banners()` | `AllBanners` | [Banners and codes](guides/banners-and-codes.md) |
| Select current regional banners | `current_banners()` | `AllBanners` | [Banners and codes](guides/banners-and-codes.md) |
| Select upcoming and teased banners | `upcoming_banners()` | `AllBanners` | [Banners and codes](guides/banners-and-codes.md) |
| Read source-listed active codes | `redeem_codes()` | `RedeemCodes` | [Banners and codes](guides/banners-and-codes.md) |
| Read character tiers by role | `tier_list()` | `TierList` | [Tiers and teams](guides/tiers-and-teams.md) |
| Read ranked team compositions | `team_tier_list()` | `TeamTierList` | [Tiers and teams](guides/tiers-and-teams.md) |

Method signatures and linked models are in the [Endfield client reference](../../reference/endfield/client.md).
The identifier lists use the shared `prydwen.core.models.Identifier` contract.

## Work with the data

Use exact identifiers returned by the matching discovery method. Gear names can repeat, so a display name is insufficient to select a piece reliably.
Build recommendations retain grouped alternatives, source comparisons, and the assumptions attached to them.

Collection and guide results expose dataset [provenance and diagnostics](../../concepts/provenance-and-diagnostics.md).
Individual `Gear` and `GearSet` results are entity models and do not carry dataset metadata.
Asset fields contain references; accessing them does not download an image.

Both game clients share the same [lifecycle](../../concepts/clients-and-lifecycle.md), [cache behavior](../../concepts/caching-and-refresh.md), and [serialization tools](../../concepts/models-and-serialization.md).
