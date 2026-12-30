# Testing

Install development and documentation dependencies from a supported Python interpreter, then run the checks relevant to the change:

```console
python -m pip install -e ".[dev,docs]" -c constraints/docs.txt
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m mypy
python scripts/check_docs_coverage.py
python scripts/check_docs_examples.py
python -m mkdocs build --strict
python -m build
```

Unit tests parse captured source HTML and test explicit stat, date, asset, and error semantics. Integration tests invoke all public methods using an injected fake transport, check cache round trips and forced refreshes, and verify expired data is filtered at read time.

Fixtures live in `tests/fixtures/endfield/` and `tests/fixtures/star_rail/`. Each has a URL, capture date, original document hash, fixture hash, and transformation note in `manifest.json`. The fixture rewrite retains semantic source DOM, removes SVG geometry, and reframes literal inline data across short script chunks. All records remain available for identity/count regression checks.

`tests/star_rail/` covers current and legacy guide layouts, Trailblazer forms, both gear categories, detail-page effects, recommended-character JSON, separate mode rankings, live-versus-beta selection, official-ID lookup, and caching. These tests require no HSR Cards installation or rendering dependencies. `tests/live/test_star_rail.py` exercises both providers through the public client when live tests are explicitly selected.

Counts are fixture expectations, not live assumptions. Tests should also cover representative source values and grouping boundaries so a parser cannot pass by returning records with empty fields.

## Documentation checks

Three checks protect different parts of the published site:

| Command | What it establishes |
| --- | --- |
| `python scripts/check_docs_coverage.py` | Public API inventory, canonical reference ownership, and semantic member documentation. |
| `python scripts/check_docs_examples.py` | Selected documented examples still run against offline inputs. |
| `python -m mkdocs build --strict` | Pages, navigation, source extraction, and internal links render without warnings. |

A successful render alone does not establish API or example coverage. Keep all three checks in the documentation workflow. Normal builds and example checks do not need a developer cache or live guide requests. See [maintaining documentation](documentation.md) for authoring details.

## Character guide fixtures

`tests/fixtures/endfield/character_builds/` contains deterministic gzip captures for all 36 characters inspected on November 27, 2026, with a separate provenance manifest. These retain the Review, Build, and Teams DOM, literal guide properties, and the relevant equipment/character catalogs. Kit details, navigation, and SVG drawing geometry are omitted. The manifest records both compressed and decompressed fixture hashes.

The regression suite checks every captured character's build/team/rotation counts, model round trips, unavailable sections, and concise output against its full model. It allows changes only to designated prose fields and the `detailed` flag; every chart, action, comparison, link, highlighted phrase, and collection length must remain equal. Representative cases cover pie rounding and zero slices, timed calibration, actorless instructions, implicit page owners, flexible rosters, grouped replacements, duplicate kit slots, setless loadouts, and unequipped baselines.

Integration tests check that both detail modes share a full persistent guide, forced refresh affects one character, failed refreshes preserve old data, simultaneous modes share one request, and group clearing invalidates a pending write. The opt-in live guide check uses Si and verifies concise cache reuse.

## Live checks

Star Rail's December 5, 2026 character-guide captures cover all 94 HSR forms in the source index. `tests/fixtures/star_rail/character_guides/manifest.json` records each canonical URL, capture date, original HTML hash, transformed HTML hash and compressed fixture hash. `tests/star_rail/test_character_sections.py` checks every tab, kit group, level/ascension step, material group, analytics distribution, editorial team, source icon and model round trip. It also verifies lossless structured compact output, ally-specific skills, Affinitive Eidolons, mixed/Flex equipment rows, DOM-only fallback and old-cache replacement.

```console
python -m pytest -m live tests/live
```

Live tests make external requests, use a temporary cache, and may fail when the source changes or requests encounter an unresolved challenge. They are excluded from the default test run. CI remains offline and does not crawl the site.
