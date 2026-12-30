# Changelog

## 1.0.2 - 2026-12-30

- Document public model fields, computed outputs, properties, units, availability, and serialization behavior for both games.
- Generate API reference from source signatures and docstrings, with complete shared and game-specific model contracts.
- Add separate Endfield and Star Rail quickstarts, task guides, shared concepts, and contributor documentation.
- Refresh the documentation theme, navigation, search, and mobile layouts while retaining existing page URLs.
- Validate API coverage and offline documentation examples in CI, rebuild for source changes, and constrain the tested documentation toolchain.

## 1.0.0 - 2026-12-30

- Use `prydwen.version.__version__` as the single source for build and runtime versions.
- Add tagged PyPI releases through GitHub Actions OIDC Trusted Publishing.
- Repair missing maintainer documentation links so strict MkDocs builds succeed.
- Expand Star Rail character guides to schema version 2 with complete profile and conditional skill models, observed analytics for all four endgame modes, nested source content, editorial slot alternatives and Prydwen CDN icons.
- Make Star Rail `detailed=False` remove narrative sections and descriptions while preserving analytics, skill parameters, equipment/stat conditions and saved maintainer reviews; cache the full model before projection.
- Add offline character-guide captures and regression coverage for all 94 published HSR forms inspected with global Python Playwright on December 5, 2026.
- Add `Prydwen.StarRail()` with HSR Cards build extraction, separate character forms and official live Nanoka IDs.
- Add Light Cone detail stats/effects, separate relic/planar details, explicit recommended-character relationships, MOC/PF/AS tier methods, banners, and codes.
- Add versioned raw Nanoka caching, per-game cache clearing, and captured HSR regression tests for current and legacy page layouts.
- Add Star Rail `character_build(review_done=True, review=...)` with completed-review defaults, optional overrides, and persisted review updates for cached or freshly fetched full guides.
- Add the asynchronous `Prydwen.Endfield()` client and the first thirteen data methods.
- Add `character_build()` with complete builds, review ratings, best teams, optional damage pies, and timed or ordered rotations.
- Add concise prose views that preserve all structured records, highlights, media, and shared full-guide caches, with regression captures for every inspected character.
- Parse character and equipment catalogs, gear sets, regional banners, redeem codes, and both tier lists.
- Preserve source identifiers, item assets, unknown stats, duplicate role/form placements, and team-slot alternatives.
- Add persistent validated JSON caches and shared cache clearing.
- Add aiohttp transport with bounded Cloudflare fallback through a serialized worker.
- Add offline fixture tests, package checks, and a GitHub Pages documentation workflow.
