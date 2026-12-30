# Provenance and diagnostics

Dataset results describe where their data came from and how the current call obtained it. Use that metadata when displaying freshness, investigating missing fields, or recording a reproducible source snapshot.

## Source time and read time

| Attribute | What it describes |
| --- | --- |
| `source.url` | Primary document used to establish this dataset. |
| `source.fetched_at` | Timezone-aware instant when that document was fetched. Preserved across cache reads. |
| `source.updated_on` | Publication update date parsed from the page, when present. |
| `source.content_sha256` | Digest identifying the fetched source text. |
| `source.parser_version` | Parser revision recorded for cache compatibility. |
| `source.extraction` | `dom`, `dom+embedded`, or `json`, identifying the extraction route. |
| `delivery.from_cache` | Whether this loader read served a validated cached resource. |
| `delivery.read_at` | Timezone-aware instant of the current read. |

`delivery` is attached by the loader and excluded from model serialization. It can be `None` on a model constructed or parsed directly. Guard it before accessing its attributes.

Not every result is a dataset. Discovery methods returning `list[Identifier]`, Endfield gear selections, and Star Rail character summaries do not acquire `source` or `delivery` simply because a cached dataset was used to produce them. Follow the method's return model in the [API reference](../reference/index.md).

## Independent versions and providers

Package version, parser revision, payload schema version, source patch labels, and game-data version answer different questions. A newer installed package can return an older valid source snapshot. A guide's section update label can differ from both the page publication date and the game patch.

Star Rail's `.nanoka` metadata records its separate identity-enrichment provenance, including the selected live game version and provider source records. `.source` continues to describe the primary Prydwen document. Neither timestamp alone establishes the age of every relationship in a result.

## Inspect recorded issues

Optional extraction gaps can produce diagnostics while the rest of the dataset remains usable. This fragment assumes an active client:

```python
result = await client.characters()
for issue in result.diagnostics:
    print(issue.code, issue.message)
    print(issue.record_key, issue.field_path)
```

| Field | Use |
| --- | --- |
| `code` | Machine-readable category, such as `official_id_unresolved`. |
| `message` | Human-readable explanation and known source context. |
| `record_key` | Affected record identifier, if known. |
| `field_path` | Affected attribute location, if supplied by the parser. |

An empty diagnostic list means no recoverable issue was recorded. It does not certify that the source published every possible section. Required identities or structure that cannot be interpreted raise an [exception](errors-and-recovery.md) instead of producing an apparently successful empty dataset.

## Missing values are contextual

Treat missing values according to the specific field contract:

| Value or state | Interpretation |
| --- | --- |
| `None` | Unknown, unavailable, inapplicable, or absent; consult the field description. |
| Numeric zero | An observed zero, where the field is present. |
| Empty collection | No records were retained or published under that field's rules. |
| Explicit availability state | A section can be pending, unavailable, or published. |

For example, Star Rail analytics distinguish unavailable partner data (`None`) from an explicitly published empty partner dataset (`[]`). Endfield build availability records distinguish unpublished sections from populated sections. Avoid replacing missing numeric values with zero or treating every empty list as an upstream error.

The [shared model reference](../reference/shared-models.md) defines metadata fields. Game-specific availability appears in the [Endfield build guide](../games/endfield/guides/character-builds.md) and [Star Rail profiles and skills guide](../games/star-rail/guides/profiles-and-skills.md).
