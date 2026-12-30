# prydwen-py

An async Python client for [Prydwen](https://www.prydwen.gg/) guide data for **Arknights: Endfield** and **Honkai: Star Rail**, with typed models and persistent caching. See the [documentation](docs/index.md) for the full API.

## Installation

Requires Python **3.11 or newer**.

```console
pip install prydwen-py
```

## Arknights: Endfield

```python
import asyncio

from prydwen import Prydwen


async def main():
    async with Prydwen.Endfield() as client:
        characters = await client.characters()
        for character in characters.characters:
            print(character.identifier, character.name)


asyncio.run(main())
```

## Honkai: Star Rail

```python
import asyncio

from prydwen import Prydwen


async def main():
    async with Prydwen.StarRail() as client:
        build = await client.character_build("acheron")
        print(build.character.name, build.character.official_id)


asyncio.run(main())
```

## Credits

- [Prydwen Institute](https://www.prydwen.gg/) for guide content and asset URLs.
- [Nanoka](https://static.nanoka.cc/manifest.json) for live Star Rail catalogs and official IDs.
- HSR Cards for Star Rail build extraction and model contracts.
- [SKPort](https://github.com/MR-LORD-REX/skport-py) for stat references and documentation layout.
