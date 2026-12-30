# Maintaining documentation

The site combines handwritten workflows with a source-generated API reference. Update Python contracts and their Google-style docstrings when the public API changes; update guides when those changes affect how someone uses the library.

## Preview and validate

```console
python -m pip install -e ".[docs]" -c constraints/docs.txt
python -m mkdocs serve
```

Before submitting changes, run:

```console
python scripts/check_docs_coverage.py
python scripts/check_docs_examples.py
python -m mkdocs build --strict
```

On Windows, use a supported interpreter such as `py -3.12` in place of `python` if needed. The generated site is written to `site/`; building does not fetch guide data, execute ordinary code examples, or edit the source documentation.

## Put information where readers need it

| Content | Location |
| --- | --- |
| First installation and complete first request | `docs/getting-started/` |
| Shared lifecycle, cache, metadata, serialization, and errors | `docs/concepts/` |
| Game capability maps and task guides | `docs/games/<game>/` |
| Exact callable and model contracts | `docs/reference/` and source docstrings |
| Architecture, validation, and release process | `docs/maintainers/` |

The root `docs_guide.md` records the planning guide. It is outside `docs_dir` and is not automatically published. Existing `docs/guides/` and earlier reference paths retain useful entry points for previous links; keep compatibility pages when moving established content.

## Reference ownership and generation

`scripts/docs_api.py` defines the supported inventory and canonical page ownership. Reference pages use mkdocstrings directives to render actual signatures, type annotations, and docstrings. `scripts/docs_reference.py` adds Pydantic field metadata during rendering, including requiredness, defaults, constraints, computed outputs, excluded fields, and inheritance.

Keep one canonical target per object. Use fully qualified names for links because both games define names such as `Character`, `Identifier`, and `CharacterBuild`. Display a supported import path, including the defining module where a nested model is not re-exported. Describe aliases, such as Star Rail `BuildCardData`, beside their underlying contract rather than rendering duplicate ownership.

Do not copy signatures or field schemas into handwritten reference tables. Capability maps explain which operation to choose; source-generated reference supplies its precise contract.

## Write useful docstrings

Public methods should explain their purpose, accepted arguments, return semantics, relevant errors, and effects. Give units and identity namespaces. Explain whether a refresh also updates discovery or enrichment, whether a method writes local state, and how missing values are represented.

Model `Attributes` entries should explain domain meaning rather than repeat a type. Distinguish nullable required fields from optional defaults, unknown values from zero, source order from priority order, and observed measurements from calculations. Document public properties and model methods as well as stored and computed fields.

Inherited domain fields should link to their declaring contract. Avoid exposing Pydantic implementation methods as domain API on every model page.

## Keep examples executable

Quickstarts include imports, an async entry point, context setup, and useful output. Label shorter fragments with the context they require. Use discovery methods unless the identifier itself is the lesson, and avoid indexing optional collections without a guard.

`scripts/check_docs_examples.py` verifies selected, explicitly marked examples using captured inputs and injected transports. Add or extend a check when a documented workflow changes. Ordinary code fences are rendered for readers and are not executed during a build. Keep optional live verification separate from site validation.

## Review the published result

Check the navigation, game labels, narrow-screen code blocks, method-to-return-type links, nested model links, and old entry points. A strict build catches rendering and link warnings; the API coverage and offline example checks catch different kinds of drift.

The site documents the current API. Package version, parser revision, model schema version, and source game version remain separate concepts. If multiple supported package releases later need separate sites, integrate their artifacts with the existing Pages publisher before introducing another deployment mechanism.

## Renderer dependencies

The docs extra bounds MkDocs, Material, and the Python reference handler to the tested release lines. `constraints/docs.txt` records the resolved documentation toolchain used locally and in CI. Update the bounds and constraints together, install in a clean environment, and rerun coverage, examples, and the strict build before accepting a renderer update.

Material 9.8 reports support through 5 May 2027 and identifies Zensical as its maintained successor. This site keeps the existing MkDocs workflow; evaluate directive rendering, Pydantic contract tables, cross-references, navigation, and Pages artifacts before migrating. Source docstrings and ordinary Markdown remain the documentation inputs.
