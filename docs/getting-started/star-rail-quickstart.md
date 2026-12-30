# Star Rail quickstart

Discover playable character forms and retrieve a structured guide with `Prydwen.StarRail`.
Install the package first using the [installation guide](installation.md).

## Make your first request

Save this example as `star_rail_example.py` and run `python star_rail_example.py`.
The client reads Prydwen content and uses Nanoka's live catalogs to resolve official IDs and fallback artwork.
The first run stores results in `.prywen_cache` under the current working directory; subsequent reads reuse those results.

<!-- offline-example: star-rail -->
```python
import asyncio

from prydwen import Prydwen


async def main() -> None:
    async with Prydwen.StarRail() as client:
        catalog = await client.characters()
        print(f"Character forms: {catalog.total_count}")
        for character in catalog.characters[:5]:
            print(character.identifier, character.name, character.official_id)

        # A summary lookup uses the index, without fetching the guide page.
        character = await client.get_character("acheron")
        print(character.name, character.path)

        build = await client.character_build(character.identifier)
        for option in build.light_cones:
            print(option.name, option.superimposition, option.reason)

        for group in build.profile.skill_groups:
            print(group.title, [skill.name for skill in group.skills])

        print("Fetched:", build.source.fetched_at)
        if build.delivery is not None:
            print("From cache:", build.delivery.from_cache)


asyncio.run(main())
```

`"acheron"` is a source-form slug. Discover alternatives with `list_characters()`.
An official ID can remain `None` when no unique catalog match is available.
If your application already has an event loop, await the async function from that loop.

## Choose the right result

| Task | Call | What you receive |
| --- | --- | --- |
| Show character summaries | `characters()` | Every source form and dataset provenance. |
| Populate a form selector | `list_characters()` | Slugs, names, official IDs, and alternate IDs. |
| Resolve a single summary | `get_character(identifier)` | A character entity from the index. |
| Read recommendations and kit data | `character_build(identifier)` | A complete guide with profile, equipment, analytics, and teams. |
| Keep structured data with less prose | `character_build(identifier, detailed=False)` | A compact projection of the full cached guide. |

## Continue

- [Explore all Star Rail capabilities](../games/star-rail/index.md).
- [Understand character forms and identities](../games/star-rail/guides/identities-and-forms.md).
- [Navigate a character build](../games/star-rail/guides/character-builds.md).
- [Look up signatures and return types](../reference/star-rail/client.md).
