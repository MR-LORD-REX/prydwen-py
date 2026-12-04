import gzip
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from prydwen.core.transport import FetchedPage
from prydwen.games.star_rail.identity import NanokaIndex
from prydwen.parsing.document import Document

FIXTURES = Path(__file__).parents[1] / "fixtures" / "star_rail"
CAPTURE_TIME = datetime(2026, 12, 4, 10, tzinfo=UTC)


@pytest.fixture(scope="session")
def hsr_manifest():
    return json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def hsr_pages(hsr_manifest):
    return {
        entry["fixture"]: gzip.decompress((FIXTURES / entry["fixture"]).read_bytes()).decode("utf-8")
        for entry in hsr_manifest
    }


@pytest.fixture(scope="session")
def nanoka_index(hsr_pages):
    def records(kind):
        payload = json.loads(hsr_pages[f"live-{kind}.json.gz"])
        return {int(key): {**row, "id": int(key)} for key, row in payload.items()}

    return NanokaIndex(
        version="4.7",
        characters=records("character"),
        light_cones=records("lightcone"),
        relic_sets=records("relicset"),
    )


@pytest.fixture
def hsr_document(hsr_manifest, hsr_pages):
    def load(filename):
        entry = next(entry for entry in hsr_manifest if entry["fixture"] == filename)
        return Document(hsr_pages[filename], entry["url"], CAPTURE_TIME)

    return load


class CapturedTransport:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    async def fetch(self, url):
        self.calls.append(url)
        return FetchedPage(self.pages[url], url, CAPTURE_TIME)


@pytest.fixture
def hsr_transports(hsr_manifest, hsr_pages):
    pages = {
        entry["url"]: hsr_pages[entry["fixture"]]
        for entry in hsr_manifest
        if not entry["fixture"].startswith("legacy-")
    }
    prydwen = CapturedTransport({url: body for url, body in pages.items() if "www.prydwen.gg" in url})
    nanoka_pages = {url: body for url, body in pages.items() if "static.nanoka.cc" in url}
    nanoka_pages["https://static.nanoka.cc/manifest.json"] = json.dumps(
        {"hsr": {"live": "4.7", "latest": "4.7.55", "available": ["4.7", "4.7.55"]}}
    )
    return prydwen, CapturedTransport(nanoka_pages)
