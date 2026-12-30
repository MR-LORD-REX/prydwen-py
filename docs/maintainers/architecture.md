# Architecture

The facade exposes independent game clients. Each game owns its domain models and pure parsers; the shared layer owns lifecycle, transport, provenance, and persistent storage.

```text
Prydwen facade
  games/<game>/client.py
    core/client.py -> core/cache.py
                   -> core/transport.py
    games/<game>/parsers/* -> parsing/*
    games/<game>/models/*
```

Game clients choose a resource, model, and pure parser. The shared loader manages context lifecycle, coalescing, cache validation, fetches, parsing workers, and atomic persistence. Parsers perform no I/O. Models do not fetch relationships or images. Public lifecycle and transport ownership are described in [clients and lifecycle](../concepts/clients-and-lifecycle.md).

## Layer boundaries

| Layer | Responsibility |
| --- | --- |
| `client.py` | Constructor aliases and cache clearing across registered games. |
| `core/client.py` | Active-context enforcement and resource load pipeline. |
| `core/cache.py` | Validated JSON envelopes, contained paths, atomic writes, and invalidation. |
| `core/transport.py` | Bounded requests, pacing, retries, and resource cleanup. |
| `parsing/` | Shared document, literal embedded-data, asset, and text utilities. |
| `games/<game>/client.py` | Public operations, lookup validation, and resource dependencies. |
| `games/<game>/parsers/` | Pure source-to-model conversion. |
| `games/<game>/models/` | Typed domain contracts and documented availability rules. |

The site uses streaming SSR, including primary DOM content inside hidden containers. Select known section roots without discarding hidden content. The embedded adapter decodes a bounded subset of literal Next.js JSON text frames, consuming length-prefixed opaque text by UTF-8 byte length before continuing. It never evaluates JavaScript or treats unstable Flight IDs/array positions as selectors. Missing optional embedded enrichment falls back to DOM with diagnostics; missing required identities raises an error.

## Character guide pipeline

The Endfield client discovers character URLs from the index and loads one guide under `character_builds/<identifier>`. Shared transport and caching still own all I/O. The pure parser is split by responsibility:

- `parsers/builds.py` validates the page owner and semantic tab/section headings, then assembles review ratings, availability, calculation setups, and chart data.
- `parsers/build_common.py` resolves source character/equipment references and converts prose to ordered safe blocks with emphasis, links, and media.
- `parsers/build_equipment.py` handles ranked recommendations, grouped replacements, individual-slot comparisons, potentials, and skill priority.
- `parsers/build_teams.py` keeps each team's guide local and extracts both timed lanes and untimed instructions. Marker positions calibrate timeline geometry; block widths describe display spans.
- `models/builds.py` defines the renderer contracts. `build_text.py` produces concise prose without filtering any structured records.

DOM order remains authoritative for rankings, loadouts, teams, and prose. Embedded literal JSON enriches identity/stats and supplies chart slices absent from the SSR chart container. Required DOM/metadata count disagreements fail explicitly. Unknown optional enrichment produces diagnostics instead of invented stats or chart values.

Full guides are always cached. Concise projection runs after loading, including on a cache hit, and cannot replace the cached full model. Dynamic cache keys are contained beneath their registered resource group. Clearing that group invalidates in-flight child writes as well as removing existing guide files.

## Star Rail enrichment

Star Rail uses the same loader and cache. Its `prepare` callbacks perform asynchronous live Nanoka or recommendation enrichment after a cache miss or forced refresh, then bind the resulting data to a pure parser. `games/star_rail/nanoka.py` owns the replaceable raw adapter. It caches the explicit `hsr.live` manifest version and three ID-keyed catalogs, preserving independent provider provenance. JSON transports retain the shared network limits and challenge handling.

The HSR build parser retains legacy section extractors in `build_common`, `build_gear`, `build_skills`, and `build_teams`. `build_current` assembles the current layout. `profile` models every skill level and conditional ally group; `analytics` separates mode-specific partners from combined equipment statistics; `editorial` retains team-slot alternatives; `content` preserves every source tab as an inert recursive content tree. `references` prefers observed Prydwen image URLs and keeps Nanoka joins independent. `models/sections.py` defines those contracts, and `CharacterBuild.schema_version=2` invalidates incompatible old guide caches through ordinary model validation. `build_text` removes narrative sections and kit descriptions only after the detailed result has been cached; structured conditions are never summarized.

Each Trailblazer path remains a separate source entry; gender aliases resolve within that path only. One tier-list dataset stores all three rankings, and one relic index supplies separate relic and planar methods. Gear details load their own pages plus explicit public recommendation endpoints, with complete results cached together. See [live checks](testing.md#live-checks) for fixture coverage and opt-in source verification.

## Add another game

Follow the [adding a game checklist](adding-a-game.md), covering client registration, source fixtures, canonical API references, and documentation examples.

Keep source keys, display names, official game IDs, and local fallback identifiers distinct. New games can use different domain models while sharing only transport/cache/provenance primitives. Do not add game-specific selectors to the shared loader.

Runtime models use lists for the user's collection contract and collection metadata directly on each dataset. There is no separate envelope object in the public return API.

## Documentation follows source contracts

The reference uses source annotations and Google-style docstrings through mkdocstrings. A documentation hook adds Pydantic-specific field metadata without making source requests. See [maintaining documentation](documentation.md) for page ownership, coverage, and offline example checks.
