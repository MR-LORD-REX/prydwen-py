# Errors and recovery

Catch a specific exception when your application has a recovery action. Operational SDK errors inherit `PrydwenError`; invalid arguments can instead raise `ValueError`, `TypeError`, or Pydantic `ValidationError`.

<!-- offline-example: star-rail -->
```python
import asyncio

from prydwen import Prydwen
from prydwen.exceptions import NotFoundError, PrydwenError


async def main() -> None:
    try:
        async with Prydwen.StarRail() as client:
            # Deliberately request an unknown identity to exercise recovery.
            character = await client.get_character("missing-character")
            print(character.name)
    except NotFoundError as error:
        print(f"No indexed match: {error.url}")
    except PrydwenError as error:
        print(f"Guide data is unavailable: {error}")
        raise


asyncio.run(main())
```

An unknown or ambiguous identifier is different from a missing optional field. Discover valid identities before lookups, and check field availability before rendering. See [Endfield identifiers](../games/endfield/guides/identities.md) and [Star Rail identities and forms](../games/star-rail/guides/identities-and-forms.md).

## Match the failure to a response

| Exception | Meaning | Useful response |
| --- | --- | --- |
| `ClientClosedError` | A data operation needs an active, unused client context. | Open a new client with `async with`. |
| `NotFoundError` | A requested page or lookup identifier is absent. | Check the identifier; refresh discovery if the source added a new entity. |
| `RequestTimeoutError` | A request exceeded its timeout after bounded retries. | Retry later or adjust the application's configured timeout. |
| `RateLimitError` | HTTP 429 remains after bounded retries. | Back off and reduce request frequency. |
| `HTTPStatusError` | An unsuccessful HTTP response remains. | Inspect `.url` and `.status`. |
| `CloudflareChallengeError` | A recognized challenge remained after fallback. | Report source unavailability and try again later. |
| `NetworkError` | Other request, response-size, content-type, or origin validation failure. | Inspect the cause before retrying. |
| `ParseError`, `UpstreamSchemaError` | Required source structure or data cannot be interpreted. | Record the source and error; update the affected parser and fixture. |
| `CacheError`, `CacheWriteError` | Storage is unavailable, unsafe, or could not be written. | Check the cache root and filesystem access. |

`NotFoundError` and `RateLimitError` are HTTP status errors, which are also network errors. Catch them before a broader `NetworkError` handler. The full hierarchy is in the [exception reference](../reference/exceptions.md).

Star Rail ambiguous names raise `ValueError` rather than selecting an arbitrary form. Review override validation can raise Pydantic `ValidationError`. Optional source gaps are generally recorded as [diagnostics](provenance-and-diagnostics.md#inspect-recorded-issues); a required identity failure raises an exception.

## Request policy

Owned transports use a 10-second minimum request interval by default. They retry transient network failures and HTTP `429`, `500`, `502`, `503`, and `504` responses with a bounded policy of up to three attempts. A valid `Retry-After` value is honored up to 60 seconds per retry; otherwise the transport uses backoff. Redirects and a recognized challenge can require additional individual requests within an attempt.

The transport starts with aiohttp and uses its serialized requests-based fallback for a recognized challenge. An ordinary HTTP 403 is handled as an HTTP error. A remaining challenge raises `CloudflareChallengeError`.

Requests enforce timeout, response-size, content-type, and origin checks. Configure owned transports through the [client options](clients-and-lifecycle.md#configure-requests). Injected transports implement their own request policy.

## Refresh failures and cancellation

A failed forced refresh raises while preserving an older valid cache file. A later ordinary read can still use that file. This lets applications decide whether to present an older snapshot after a visible refresh failure.

Context exit waits for tracked blocking fallback work before closing its sessions. Cancelling an await cannot forcibly stop an in-progress synchronous request, so cleanup can take until its network timeout. Preserve cancellation in your application instead of catching every `BaseException` as a request failure.

## Logging

The package installs a `NullHandler` and does not configure application logging. Use Python's logging configuration when investigating cache or transport behavior; the SDK's logger is `prydwen`.
