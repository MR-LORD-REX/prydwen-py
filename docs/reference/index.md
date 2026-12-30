---
description: Source-generated clients, exceptions, and complete typed output contracts for both supported games.
---

# API reference

Find the exact signature, accepted arguments, return type, or nested field for an integration.
Reference content is generated from the same Python source as the library; the [game guides](../getting-started/choosing-a-client.md) explain which operation to choose.

| Entry point | What it covers |
| --- | --- |
| [Prydwen facade](facade.md) | Game constructors and cache maintenance |
| [Endfield client](endfield/client.md) | All Endfield data methods and configuration |
| [Star Rail client](star-rail/client.md) | All Star Rail data methods and configuration |
| [Shared models](shared-models.md) | Source provenance, diagnostics, delivery, and image references |
| [Exceptions](exceptions.md) | Recoverable failures and their hierarchy |

## Endfield models

- [Identities and characters](endfield/models/identities-and-characters.md)
- [Character builds and recommendations](endfield/models/builds.md)
- [Equipment and stats](endfield/models/equipment-and-stats.md)
- [Banners and codes](endfield/models/banners-and-codes.md)
- [Tiers and teams](endfield/models/tiers-and-teams.md)

## Star Rail models

- [Identities, assets, and review status](star-rail/models/identities-and-assets.md)
- [Catalogs and equipment](star-rail/models/catalogs-and-equipment.md)
- [Builds and recommendations](star-rail/models/builds-and-recommendations.md)
- [Profiles and skills](star-rail/models/profiles-and-skills.md)
- [Analytics and team measurements](star-rail/models/analytics-and-teams.md)
- [Structured source content](star-rail/models/content.md)
- [Banners and codes](star-rail/models/banners-and-codes.md)
- [Tiers](star-rail/models/tiers.md)

The same short name can refer to different game contracts. Object links use fully qualified
targets, and each model shows an import path that exists in the package. `BuildCardData`
is a compatibility alias for Star Rail `CharacterBuild`.
