# Models and serialization

Results are typed Pydantic models with domain attributes. They contain already loaded data and references; reading an attribute or dumping a model makes no request.

## Read the field contract

Requiredness and nullability are independent. A nullable field can still be required when constructing a model. A default factory, such as `list`, creates a new collection for each model instance. Generated reference tables show these facts alongside constraints, inherited fields, and serialization behavior.

The shared base configuration freezes field reassignment and forbids unknown constructor keys. Nested lists and dictionaries remain mutable: freezing a model does not make its contents deeply immutable. Changing a returned collection does not persist a cache update.

## Choose the output form

| Operation | Output | Typical use |
| --- | --- | --- |
| `model_dump()` | Python dictionary; values can retain types such as `Decimal`, dates, and URLs. | Python processing. |
| `model_dump(mode="json")` | Dictionary containing JSON-compatible values. | Passing data to another serializer or renderer. |
| `model_dump_json()` | Serialized JSON text. | Writing a document or sending a JSON payload. |

Decimal values serialize as strings to retain their precision. URL fields become strings in JSON mode. Dates and timestamps use JSON-compatible string representations.

## Stored fields, computed outputs, and properties

Different attributes can be visible in Python while having different serialization behavior:

| Kind | Example | In ordinary dumps? |
| --- | --- | --- |
| Stored field | Star Rail `CharacterIdentity.slug` | Yes |
| Computed output | Star Rail `CharacterIdentity.official_id` | Yes |
| Read-only Python property | Star Rail `CharacterIdentity.identifier`, `.page_url` | No |
| Excluded runtime field | Shared `Dataset.delivery` | No |

This complete example runs offline:

<!-- offline-example: serialization -->
```python
from prydwen.games.star_rail.models import CharacterIdentity

identity = CharacterIdentity(
    name="Acheron",
    slug="acheron",
    element="Lightning",
    path="Nihility",
    source_url="https://www.prydwen.gg/star-rail/characters/acheron/",
    nanoka_id=1308,
)

payload = identity.model_dump(mode="json")

assert payload["official_id"] == 1308
assert identity.identifier == "acheron"
assert "identifier" not in payload
assert "page_url" not in payload

print(identity.model_dump_json(indent=2))
```

Ordinary dumps are useful presentation outputs, but can include computed keys that a model constructor does not accept. Use `model_dump(mode="json", round_trip=True)` when you need the stored form intended for model revalidation. The SDK's cache uses that form and excludes runtime delivery information.

Star Rail [`CharacterBuild`](../reference/star-rail/models/builds-and-recommendations.md) also exposes `to_json_dict()` for its renderer-facing JSON-compatible output. Consult its contract before treating an integration payload as a persistent cache file.

## Units belong to the field

A number's meaning is not determined by its type. Endfield gear stat fractions, Endfield build comparison percentages, and Star Rail observed percentage points use different scales.

| Example | Scale |
| --- | --- |
| Endfield percent `StatValue.value` | Fraction: `0.26` represents 26%. |
| Endfield `BuildPerformance.solo_percent` | Percentage points relative to a source baseline: `100` represents 100%. |
| Star Rail percentage `ObservedValue.value` | Percentage points retained from the displayed source value. |

These values describe source observations or recommendations. The SDK does not turn every displayed stat into a calculated combat total. See [Endfield equipment and stats](../games/endfield/guides/equipment-and-stats.md) and [Star Rail analytics and teams](../games/star-rail/guides/analytics-and-teams.md) before combining measurements.

For standard Pydantic serialization options beyond the SDK-specific contracts, see the [Pydantic documentation](https://docs.pydantic.dev/latest/concepts/serialization/).
