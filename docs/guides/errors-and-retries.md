# Errors and retries

See [errors and recovery](../concepts/errors-and-recovery.md) for shared failure handling and [the exception reference](../reference/exceptions.md) for the hierarchy. Operational SDK errors inherit `PrydwenError`; invalid arguments can raise `ValueError`, `TypeError`, or Pydantic `ValidationError`. Import concrete exceptions from `prydwen.exceptions`.

```python
from prydwen import Prydwen
from prydwen.exceptions import CloudflareChallengeError, NotFoundError, PrydwenError


async def show_gear() -> None:
    try:
        async with Prydwen.Endfield() as endfield:
            identities = await endfield.list_gears()
            if identities:
                piece = await endfield.gear(identities[0].identifier)
                print(piece.name)
    except NotFoundError as error:
        print(error.url, error.status)
    except CloudflareChallengeError:
        print("The source is currently unavailable behind a challenge.")
    except PrydwenError as error:
        print(error)
```

- `ClientClosedError`: a method ran outside its active context, or the context was reused.
- `NetworkError` / `RequestTimeoutError`: a request could not complete.
- `HTTPStatusError`, `NotFoundError`, `RateLimitError`: an unsuccessful HTTP result or absent lookup identifier.
- `CloudflareChallengeError`: the recognized challenge remained after fallback.
- `ParseError` / `UpstreamSchemaError`: required page structure or identities changed.
- `CacheError` / `CacheWriteError`: unsafe/unavailable storage or an unsuccessful atomic write.

Invalid method arguments can raise `ValueError`, `TypeError`, or Pydantic `ValidationError`. Missing optional fields and unknown labels can produce diagnostics; a required identity failure is an exception, never an empty successful result.

## Request policy

The default interval between requests is 10 seconds per owned transport. aiohttp is used first; recognized challenges switch that transport to a requests-based cloudscraper session on a serialized worker. Ordinary 403s do not trigger challenge handling. HTTP 429 and selected transient 5xx/network failures receive bounded retries; `Retry-After` is honored up to 60 seconds per retry. See the [request policy](../concepts/errors-and-recovery.md#request-policy) for exact limits.

Timeouts, maximum body size, TLS validation, and origin checks apply to requests. Cancelled callers do not leave a fallback session in concurrent use: context exit waits for tracked blocking work before closing it. Cancellation cannot forcibly interrupt a running requests call, so cleanup may take up to its network timeout.

Inside an async function with `Prydwen` imported:

```python
async with Prydwen.Endfield(timeout=20, request_interval=10, max_response_bytes=8_000_000) as endfield:
    result = await endfield.tier_list()
```

The package logger has a `NullHandler` and does not print. Configure Python logging in your application if you want cache/debug events.
