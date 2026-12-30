# Output models

Both games now have a complete source-generated model reference.
Each contract includes its import path, linked nested types, defaults, required inputs,
inherited fields, computed outputs, Python properties, and serialization exclusions.

- [Shared provenance, assets, and diagnostics](shared-models.md)
- [Endfield model groups](index.md#endfield-models)
- [Star Rail model groups](index.md#star-rail-models)
- [Working with models and serialization](../concepts/models-and-serialization.md)

Models freeze field assignment, while nested lists and dictionaries remain mutable.
Optional values and empty collections retain each field's documented meaning.

## Shared provenance

[Shared models](shared-models.md) define source snapshots, diagnostics, runtime delivery metadata, and assets.

## Identity and characters

Browse [Endfield characters](endfield/models/identities-and-characters.md) or [Star Rail identities](star-rail/models/identities-and-assets.md) and [catalogs](star-rail/models/catalogs-and-equipment.md).

## Character guides

See [Endfield builds](endfield/models/builds.md) and [Star Rail builds](star-rail/models/builds-and-recommendations.md), with separate [profiles](star-rail/models/profiles-and-skills.md) and [analytics](star-rail/models/analytics-and-teams.md).

## Equipment and stats

Compare [Endfield equipment](endfield/models/equipment-and-stats.md) and [Star Rail equipment](star-rail/models/catalogs-and-equipment.md). Units and availability follow each field's domain contract.

## Banner models

[Endfield banners](endfield/models/banners-and-codes.md) and [Star Rail banners](star-rail/models/banners-and-codes.md) retain source sections and regional schedules.

## Code models

Code records and rewards share the banner-and-code reference group for [Endfield](endfield/models/banners-and-codes.md) and [Star Rail](star-rail/models/banners-and-codes.md).

## Tier and team models

Read [Endfield tiers and teams](endfield/models/tiers-and-teams.md), [Star Rail tiers](star-rail/models/tiers.md), and [Star Rail analytics and teams](star-rail/models/analytics-and-teams.md).
