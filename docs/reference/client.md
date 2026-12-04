# Prydwen client

```python
from prydwen import Prydwen
```

`Prydwen.Endfield` and `Prydwen.StarRail` are game client constructors, available without constructing the facade.

## Endfield constructor

```python
Prydwen.Endfield(
    *,
    cache_dir=None,
    timeout=30,
    request_interval=10,
    max_response_bytes=8_000_000,
    transport=None,
)
```

- `cache_dir`: string or Path cache root; default `<cwd>/.prywen_cache` captured at construction.
- `timeout`: positive request timeout in seconds.
- `request_interval`: nonnegative delay between request starts; default 10 seconds follows the inspected source crawl guidance.
- `max_response_bytes`: positive decoded-response limit.
- `transport`: optional implementation of the internal `PageTransport` protocol. Injected transports remain caller-owned; the normal client owns and closes its HTTP sessions.

Construction and imports do not fetch data or create cache directories. Use one active asynchronous context. A closed client cannot be reopened, and contexts cannot be nested.

## Star Rail constructor

`Prydwen.StarRail()` accepts the same options plus `nanoka_transport=None`, a caller-owned transport for raw Nanoka JSON. Its Prydwen transport covers HTML and public recommended-character JSON responses. Owned transports are started and closed together. See [Star Rail methods](star-rail.md) for the live-only identity policy and public methods.

## Clear cache

```python
await Prydwen.clear_cache(game=None, *, resource=None, cache_dir=None)
```

`game` accepts `"arknights-endfield"`, `"star-rail"`, or None for all supported games. `resource` selects a known resource key or None for the whole game. With no game specified, a resource applies to supported games that expose it. Resource and game names are validated; arbitrary filesystem paths are not accepted as selectors. Use `cache_dir` to match a client's custom root.

The `"character_builds"` resource selects the entire group of character guides. It keeps the character discovery index unless that index or the whole game is also cleared.

This operation requires no HTTP client and makes no requests. A missing cache is harmless. Unsafe linked targets and filesystem failures raise `CacheError`.
