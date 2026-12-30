# Maintainer review metadata

Use `review_done=True` to save a local review record alongside a full Star Rail character guide.
This metadata belongs to the cached guide and is independent of Prydwen's editorial review text and gameplay tier ratings.

## Record a completed review

This complete example records a review and checks that an ordinary later read preserves it:

<!-- offline-example: star-rail -->
```python
import asyncio

from prydwen import Prydwen


async def main() -> None:
    async with Prydwen.StarRail() as client:
        reviewed = await client.character_build(
            "acheron",
            detailed=False,
            review_done=True,
            review={
                "reviewer": "documentation-team",
                "note": "Checked recommendation conditions and skill priorities.",
            },
        )
        assert reviewed.review.status == "reviewed"
        assert reviewed.review.reviewer == "documentation-team"
        assert reviewed.review.reviewed_at is not None
        print(reviewed.review.status, reviewed.review.reviewed_at)

        saved = await client.character_build("acheron")
        assert saved.review == reviewed.review
        assert saved.detailed is True
        print("Saved review:", saved.review.reviewer)


asyncio.run(main())
```

When completing a review, omitted fields receive these defaults:

| Field | Default |
| --- | --- |
| `status` | `"reviewed"` |
| `reviewer` | `"maintainer"` |
| `reviewed_at` | Current UTC time from the client clock. |
| `note` | `None` |

Without a completed or supplied review, a newly parsed guide uses `ReviewInfo()` with `status="draft"` and nullable metadata.

## Override fields deliberately

`review` accepts a mapping or a `ReviewInfo` instance.
Only fields explicitly set on a `ReviewInfo` instance override the completion defaults.
Supported states are `"draft"`, `"reviewed"`, and the compatibility state `"approved"`.
An explicit `None` is respected for nullable fields, including `reviewer`, `reviewed_at`, and `note`.
An explicit `status="draft"` also remains draft even when `review_done=True` triggers persistence.

Inputs are validated before requests. Providing `review` without `review_done=True` raises `ValueError`.
Non-boolean flags or an unsupported review container raise `TypeError`; invalid review fields raise Pydantic `ValidationError`.

## Understand persistence and refresh

The client updates the full cached guide before returning it, including on a cache hit.
`detailed=False` applies afterward and preserves the complete review record.
Ordinary later reads reuse that saved record, including from another client using the same cache directory.

A later `force_new=True` reparses the guide and uses its default review state unless that same call also supplies `review_done=True` and any overrides you want to retain.
Keep durable editorial history in your application's own storage if it must outlive cache refreshes or clearing.

A review update writes the cache. A failed write raises `CacheWriteError` and preserves the previous valid cache file.
`delivery.from_cache` still describes where the underlying guide was read; `True` does not imply the review call performed no write.

See [review and identity models](../../../reference/star-rail/models/identities-and-assets.md), [`character_build()`](../../../reference/star-rail/client.md), and [caching](../../../concepts/caching-and-refresh.md).
