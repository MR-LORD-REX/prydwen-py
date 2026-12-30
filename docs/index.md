---
title: Typed Prydwen data for Python
description: Build with async clients, structured game guides, and persistent caching for Arknights Endfield and Honkai Star Rail.
hide:
  - navigation
  - toc
---

<div class="hero" markdown>

<span class="eyebrow">prydwen-py · Python 3.11+</span>

# Game guides.<br>Ready for your application.

Access Prydwen character builds, equipment, banners, and tiers through async Python clients. Work with typed results and reuse them from a persistent local cache.

[Get started :material-arrow-right:](getting-started/installation.md){ .md-button .md-button--primary }
[Explore the API](reference/index.md){ .md-button }

</div>

<div class="grid cards game-cards" markdown>

-   :material-hexagon-multiple-outline: **Arknights: Endfield**

    ---

    Operator builds, weapon recommendations, gear sets, team rotations, and regional banners.

    [Explore Endfield :material-arrow-right:](games/endfield/index.md)

-   :material-star-four-points-outline: **Honkai: Star Rail**

    ---

    Character forms, official IDs, Light Cones, relics, skill profiles, and endgame analytics.

    [Explore Star Rail :material-arrow-right:](games/star-rail/index.md)

</div>

## Your first request

Install the package, choose a game, and open an async client context. Data calls reuse valid cached resources and fetch them when needed. Request an explicit refresh when you need a new source snapshot.

```console
python -m pip install prydwen-py
```

=== "Endfield"

    ```python
    import asyncio

    from prydwen import Prydwen


    async def main() -> None:
        async with Prydwen.Endfield() as client:
            result = await client.characters()
            for character in result.characters:
                print(character.identifier, character.name)


    asyncio.run(main())
    ```

    [Continue with the Endfield quickstart](getting-started/endfield-quickstart.md).

=== "Star Rail"

    ```python
    import asyncio

    from prydwen import Prydwen


    async def main() -> None:
        async with Prydwen.StarRail() as client:
            result = await client.characters()
            for character in result.characters:
                print(character.identifier, character.official_id)


    asyncio.run(main())
    ```

    [Continue with the Star Rail quickstart](getting-started/star-rail-quickstart.md).

## From a request to a useful result

<div class="grid cards workflow-cards" markdown>

-   :material-identifier: **Find the right identity**

    Discover source identifiers and understand character forms before requesting a guide.

    [Choose a client](getting-started/choosing-a-client.md)

-   :material-database-sync-outline: **Control freshness**

    Keep results across runs, inspect delivery metadata, and refresh the resource you need.

    [Understand caching](concepts/caching-and-refresh.md)

-   :material-code-json: **Use structured models**

    Follow nested recommendations, handle missing data, and export JSON for your application.

    [Work with models](concepts/models-and-serialization.md)

-   :material-book-open-page-variant-outline: **Look up a contract**

    Read signatures and field descriptions generated from the installed source tree.

    [Browse the reference](reference/index.md)

</div>

## About the data

Guide content comes from [Prydwen Institute](https://www.prydwen.gg/). Star Rail identities are enriched with live [Nanoka](https://static.nanoka.cc/manifest.json) catalogs. Images remain URLs for your application to use; accessing a model does not download artwork.

This is an independent Python client. Guide content and artwork belong to their respective owners. These docs describe the current source API; see the [changelog](https://github.com/MR-LORD-REX/prydwen-py/blob/main/CHANGELOG.md) for release history and the [source repository](https://github.com/MR-LORD-REX/prydwen-py) for contributions and credits.
