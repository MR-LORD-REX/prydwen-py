# Adding a game

Add a game as an independent domain client using the shared resource loader. Follow the [architecture boundaries](architecture.md#layer-boundaries) so the new game can evolve without adding its source selectors or identity rules to shared code.

## Implement the domain

1. Create `src/prydwen/games/<game>/` with `client.py`, `endpoints.py`, `models/`, and `parsers/`.
2. Define a stable game key and explicit cache resource groups. Discover entity URLs from source data instead of guessing paths.
3. Supply the game key and resource groups to the shared `GameClient`.
4. Keep asynchronous I/O in clients and transports; pass fetched documents and optional enrichment into pure parsers.
5. Return documented Pydantic models. Use shared provenance where appropriate and retain domain-specific units, identity namespaces, ordering, and missing-data rules.
6. Add the constructor alias to `Prydwen` and register the resource groups for `clear_cache()`.

Distinguish source keys, display names, official game IDs, and local fallback identifiers. A game can use different equipment or timing models while sharing transport and cache primitives.

## Establish observable behavior

Capture the smallest useful source fixtures and record their provenance. Cover first loads, persistent reuse, forced refresh, invalid arguments, missing identities, and required versus optional source gaps. Test resource-group clearing if the game uses dynamic child cache entries.

If there is an enrichment provider, expose its provenance separately from the primary guide and test failure behavior. Define who owns injected transports and which URLs they must handle.

## Add the reader's path

1. Write a game overview with a capability map and links to its guides.
2. Add a complete quickstart using dynamic discovery where practical.
3. Register the client and model reference ownership in `scripts/docs_api.py` and add source directives under `docs/reference/`.
4. Document every reachable returned model, including nested models absent from package-level exports, computed outputs, properties, and inherited domain fields.
5. Reuse the shared [concept pages](../concepts/clients-and-lifecycle.md), then explain any differences in identifiers, refresh scope, output projections, equipment units, and availability.
6. Add representative offline examples and include the pages in `mkdocs.yml` navigation.

Run the [documentation checks](testing.md#documentation-checks), inspect the rendered method-to-model links, and confirm that search results identify the game for types with common names such as `CharacterBuild`.
