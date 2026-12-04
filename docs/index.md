# prydwen-py

**Typed guide data for asynchronous Python applications.** Retrieve Arknights: Endfield or Honkai: Star Rail guides and reuse validated results from a persistent local cache.

```python
from prydwen import Prydwen

async with Prydwen.Endfield() as endfield:
    result = await endfield.characters()
    print(result.total_count)
    for character in result.characters:
        print(character.identifier, character.name)
```

The library combines public Prydwen pages with structured metadata embedded in their HTML. Star Rail also explicitly fetches public recommended-character JSON and live Nanoka catalogs for official IDs. Catalog images, reward icons, and team backgrounds remain links, ready for separate card libraries.

## Start here

- [Installation](getting-started/installation.md) and [quickstart](getting-started/quickstart.md).
- [Endfield methods](reference/endfield.md), including all arguments and returned types.
- [Star Rail methods](reference/star-rail.md), including character forms, live official IDs, gear details, and MOC/PF/AS tiers.
- [Output models](reference/output-models.md) for identities, stats, assets, tiers, and teams.
- [Caching](guides/caching.md) for `force_new`, storage location, and clearing.
- [Banners and codes](guides/banners-and-codes.md) for regional timing and source uncertainty.

Version 0.1.0 includes section catalogs and individual character guides for both games. This independent project does not claim ownership of the source guide content or artwork.
