# Clients and lifecycle

Create one client for the game you need, open it with `async with`, and await its data methods. The context owns the client's HTTP resources and closes them when the block ends, including when a request fails.

```python
import asyncio

from prydwen import Prydwen


async def main() -> None:
    async with Prydwen.Endfield() as client:
        characters = await client.characters()
        print(characters.total_count)


asyncio.run(main())
```

Use `await main()` in an existing event loop, such as a notebook. Reuse the open client for related operations within that context.

## Choose an independent game client

`Prydwen.Endfield` and `Prydwen.StarRail` are constructor aliases for the two game clients. `Prydwen` does not own a session shared by both games. Each constructor accepts its own cache root and request configuration.

| Entry point | Next step |
| --- | --- |
| `Prydwen.Endfield()` | [Endfield quickstart](../getting-started/endfield-quickstart.md) |
| `Prydwen.StarRail()` | [Star Rail quickstart](../getting-started/star-rail-quickstart.md) |
| `await Prydwen.clear_cache(...)` | [Cache maintenance](caching-and-refresh.md#override-or-clear) |

Importing the package and constructing or entering a client do not fetch game data. Data requests begin when a method needs a resource absent from its valid cache.

## A context is used once

Data methods require an active context. Calling them before entry or after exit raises `ClientClosedError`. A client context cannot be nested or reopened; construct a new client for the next context. A new client can reuse the same persistent cache.

Models hold data already loaded by a method. Reading a nested model, accessing an image URL, or serializing the result does not fetch another page. A linked character or equipment reference is not a lazy detail request.

## Configure requests

Both constructors accept these options. Their actual signatures appear in the [Endfield](../reference/endfield/client.md) and [Star Rail](../reference/star-rail/client.md) references.

| Option | Meaning | Default |
| --- | --- | --- |
| `cache_dir` | Filesystem root for persistent data. Captured when the client is constructed. | Current directory plus `.prywen_cache` |
| `timeout` | Positive network timeout, in seconds. | `30` |
| `request_interval` | Minimum seconds between requests for each owned transport. | `10` |
| `max_response_bytes` | Maximum decoded response body size, in bytes. | `8_000_000` |
| `transport` | Caller-owned transport for Prydwen requests. | Owned HTTP transport |

Star Rail also accepts `nanoka_transport` for its independent identity provider. Star Rail can use separate HTML, Prydwen JSON, and Nanoka JSON transports, so request pacing is per transport rather than a global limit across providers. See [errors and recovery](errors-and-recovery.md#request-policy) for retries and cleanup.

## Inject a transport

Transport injection supports deterministic offline integrations and application-managed HTTP resources. The structural contract is an asynchronous `fetch(url: str)` method returning `prydwen.core.transport.FetchedPage`:

```python
from datetime import datetime

from prydwen.core.transport import FetchedPage


class CapturedTransport:
    def __init__(self, pages: dict[str, str], captured_at: datetime) -> None:
        self.pages = pages
        self.captured_at = captured_at

    async def fetch(self, url: str) -> FetchedPage:
        return FetchedPage(
            html=self.pages[url],
            url=url,
            fetched_at=self.captured_at,
        )
```

Supply captured source text keyed by the requested URL and a timezone-aware capture timestamp. For JSON requests, `html` contains the JSON text. An injected Star Rail `transport` must handle both Prydwen HTML and its public recommendation JSON endpoints; use `nanoka_transport` for Nanoka URLs.

The caller starts and closes injected transports. The client only calls their `fetch()` method; it does not call custom `start()` or `close()` methods. An injected implementation is also responsible for its own limits, pacing, retries, response validation, and errors. Constructor request settings configure owned transports.

For repository examples of fixture-backed transports, see [testing](../maintainers/testing.md).
