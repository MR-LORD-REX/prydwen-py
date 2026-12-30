# Endfield quickstart

Discover operators, load a character guide, and read its recommendations with `Prydwen.Endfield`.
Install the package first using the [installation guide](installation.md).

## Make your first request

Save this example as `endfield_example.py` and run `python endfield_example.py`.
The first run fetches source pages and stores validated results in `.prywen_cache` under the current working directory.
Requests use a ten-second minimum interval by default, so an uncached guide can take a little time.

<!-- offline-example: endfield -->
```python
import asyncio

from prydwen import Prydwen


async def main() -> None:
    async with Prydwen.Endfield() as client:
        catalog = await client.characters()
        print(f"Operators: {catalog.total_count}")
        for character in catalog.characters[:5]:
            print(character.identifier, character.name)

        # Use an exact identifier from the character catalog.
        build = await client.character_build("si")
        print(build.character.name)
        for option in build.weapons:
            print(option.rank, option.weapon.name)

        for section, availability in build.availability.items():
            print(section, availability.status)

        print("Fetched:", build.source.fetched_at)
        if build.delivery is not None:
            print("From cache:", build.delivery.from_cache)


asyncio.run(main())
```

The operator catalog supplies exact identifiers; `"si"` is one example. Names and catalog contents can change upstream.
For an application that already has an event loop, call `await main()` from its async entry point instead of starting another loop.

## Choose the right result

| Task | Call | What you receive |
| --- | --- | --- |
| Show operator cards | `characters()` | Index summaries, assets, and dataset provenance. |
| Populate a selection menu | `list_characters()` | Names and exact source identifiers. |
| Render a complete guide | `character_build(identifier)` | Recommendations, teams, rotations, calculations, and availability. |
| Render shorter prose | `character_build(identifier, detailed=False)` | The same structured records with selected descriptions shortened. |
| Refresh a guide | `character_build(identifier, force_new=True)` | A fresh copy of that guide; character discovery keeps its own cache policy. |

## Continue

- [Explore all Endfield capabilities](../games/endfield/index.md).
- [Navigate a character build](../games/endfield/guides/character-builds.md).
- [Understand caching and refresh](../concepts/caching-and-refresh.md).
- [Look up signatures and return types](../reference/endfield/client.md).
