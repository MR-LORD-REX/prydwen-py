# Quickstart

Choose your game's walkthrough. Each example includes imports, async setup, a first request, and a lookup using a discovered identifier.

<div class="grid cards" markdown>

-   **Arknights: Endfield**

    Discover operators, read build recommendations, and inspect cache delivery.

    [Start with Endfield :material-arrow-right:](endfield-quickstart.md)

-   **Honkai: Star Rail**

    Discover character forms, resolve official IDs, and read a complete guide.

    [Start with Star Rail :material-arrow-right:](star-rail-quickstart.md)

</div>

Keep each game client inside `async with`. A new client can reuse a previous client's persistent cache, but an exited client context cannot be reopened.

## Identifiers

Endfield detail methods use the exact identifier returned by the relevant discovery method. Star Rail supports source slugs, unambiguous names, and official IDs for its detail lookups. [Choosing a client](choosing-a-client.md) explains the differences.

## Refresh a resource

Pass `force_new=True` to the method whose resource you want to refresh. The first request already fetches data when no valid cache exists. Related list and detail operations can share a catalog, so refresh scope matters; read [caching and refresh](../concepts/caching-and-refresh.md).
