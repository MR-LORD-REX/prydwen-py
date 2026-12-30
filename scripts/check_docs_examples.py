"""Execute explicitly marked documentation examples against captured data only.

Run from any directory with ``python scripts/check_docs_examples.py``. Each
example gets isolated temporary cache storage. The Python source is read from
Markdown, so changing the published example changes what this check executes.
"""

from __future__ import annotations

import contextlib
import functools
import gzip
import io
import json
import re
import socket
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from prydwen import Prydwen  # noqa: E402
from prydwen.core.transport import FetchedPage  # noqa: E402
from prydwen.games.endfield.client import EndfieldClient  # noqa: E402
from prydwen.games.star_rail.client import StarRailClient  # noqa: E402

EXAMPLE = re.compile(
    r"<!-- offline-example: ([a-z-]+) -->\s*```python\r?\n(.*?)^```",
    re.MULTILINE | re.DOTALL,
)
KINDS = {"endfield", "star-rail", "serialization"}
CAPTURE_TIME = datetime(2026, 12, 4, 10, tzinfo=UTC)
SOCKET_CONNECT = socket.socket.connect
SOCKET_CONNECT_EX = socket.socket.connect_ex


class CapturedTransport:
    """Serve exact captured URLs and fail immediately for uncaptured resources."""

    def __init__(self, pages: dict[str, str]) -> None:
        self.pages = pages
        self.calls: list[str] = []

    async def fetch(self, url: str) -> FetchedPage:
        key = url.rstrip("/")
        if key not in self.pages:
            raise AssertionError(f"Documentation example requested an uncaptured URL: {url}")
        self.calls.append(key)
        return FetchedPage(self.pages[key], url, CAPTURE_TIME)


def captured_pages() -> dict[str, str]:
    """Read fixture bodies without making source or provider requests."""
    pages = {}
    endfield = ROOT / "tests" / "fixtures" / "endfield"
    for path in endfield.glob("*.html"):
        pages[f"https://www.prydwen.gg/arknights-endfield/{path.stem}"] = path.read_text(encoding="utf-8")
    for folder in (endfield / "character_builds", ROOT / "tests" / "fixtures" / "star_rail"):
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        for entry in manifest:
            if entry["fixture"].startswith("legacy-"):
                continue
            body = gzip.decompress((folder / entry["fixture"]).read_bytes()).decode("utf-8")
            pages[entry["url"].rstrip("/")] = body
    pages["https://static.nanoka.cc/manifest.json"] = json.dumps(
        {"hsr": {"live": "4.7", "latest": "4.7.55", "available": ["4.7", "4.7.55"]}}
    )
    return pages


def forbid_network(*args: object, **kwargs: object) -> None:
    """Make accidental network dependencies an actionable failure."""
    raise AssertionError("Documentation examples must not open network connections")


def local_connect(connection: socket.socket, address: object) -> object:
    """Allow the Windows asyncio self-pipe while blocking external connections."""
    if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
        return SOCKET_CONNECT(connection, address)
    return forbid_network()


def local_connect_ex(connection: socket.socket, address: object) -> object:
    """Apply the same loopback-only rule to the non-raising connect variant."""
    if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
        return SOCKET_CONNECT_EX(connection, address)
    return forbid_network()


def main() -> None:
    pages = captured_pages()
    counts = dict.fromkeys(sorted(KINDS), 0)
    for path in sorted((ROOT / "docs").rglob("*.md")):
        markdown = path.read_text(encoding="utf-8")
        markers = markdown.count("<!-- offline-example:")
        examples = list(EXAMPLE.finditer(markdown))
        if markers != len(examples):
            raise AssertionError(f"{path.relative_to(ROOT)} has a malformed offline example marker")
        for number, example in enumerate(examples, 1):
            kind, source = example.groups()
            if kind not in KINDS:
                raise AssertionError(f"Unknown example kind {kind!r} in {path}")
            counts[kind] += 1
            transport = CapturedTransport(pages)
            provider = CapturedTransport(pages)
            label = f"{path.relative_to(ROOT).as_posix()} (example {number})"
            code = compile(source, label, "exec")
            with (
                tempfile.TemporaryDirectory(prefix="prydwen-docs-") as cache,
                patch.object(
                    Prydwen,
                    "Endfield",
                    functools.partial(EndfieldClient, cache_dir=cache, transport=transport),
                ),
                patch.object(
                    Prydwen,
                    "StarRail",
                    functools.partial(
                        StarRailClient, cache_dir=cache, transport=transport, nanoka_transport=provider
                    ),
                ),
                patch.object(socket.socket, "connect", local_connect),
                patch.object(socket.socket, "connect_ex", local_connect_ex),
                patch.object(socket, "create_connection", forbid_network),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                exec(code, {"__name__": "__main__"})
            if kind != "serialization" and not transport.calls:
                raise AssertionError(f"{label} did not exercise its game client")
            game = "arknights-endfield" if kind == "endfield" else "star-rail"
            if kind != "serialization" and not any(f"/{game}/" in url for url in transport.calls):
                raise AssertionError(f"{label} did not exercise the declared {kind} client")
            print(f"PASS {label}")
    missing = [kind for kind, count in counts.items() if not count]
    if missing:
        raise AssertionError(f"Missing offline documentation examples: {', '.join(missing)}")
    print(f"Verified {sum(counts.values())} documentation examples without network access.")


if __name__ == "__main__":
    main()
