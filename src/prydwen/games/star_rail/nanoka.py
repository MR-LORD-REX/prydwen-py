"""Small raw-JSON adapter, replaceable by nanoka-py without changing guide contracts."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any

from pydantic import Field

from prydwen.core.client import GameClient
from prydwen.core.models import Dataset
from prydwen.core.transport import JSONTransport, PageTransport
from prydwen.exceptions import UpstreamSchemaError
from prydwen.parsing.document import Document

from .endpoints import GAME
from .identity import NanokaIndex
from .models.common import NanokaSource

MANIFEST_URL = "https://static.nanoka.cc/manifest.json"
BASE_URL = "https://static.nanoka.cc/hsr"
RESOURCES = {"nanoka_manifest", "nanoka_catalogs"}


class LiveManifest(Dataset):
    """Live game-version selection with provenance inherited from ``Dataset``.

    Attributes:
        version: Explicit ``hsr.live`` value from Nanoka's manifest in major.minor
            form. The adapter does not substitute ``latest`` or a beta version.
    """

    version: str


class RawCatalog(Dataset):
    """Validated upstream catalog with provenance inherited from ``Dataset``.

    Attributes:
        records: Official numeric IDs mapped to the original game record
            dictionaries, retaining extra catalog fields. Parsing requires an
            English ``en`` name and normalizes each record's ``id`` to its
            integer mapping key; this does not turn Prydwen IDs into game IDs.
    """

    records: dict[int, dict[str, Any]] = Field(default_factory=dict)


def parse_manifest(document: Document) -> LiveManifest:
    """Require an explicit live HSR version instead of falling back to a beta build."""
    payload = json.loads(document.html)
    hsr = payload.get("hsr") if isinstance(payload, dict) else None
    live = hsr.get("live") if isinstance(hsr, dict) else None
    if not isinstance(live, str) or not re.fullmatch(r"\d+\.\d+", live):
        raise UpstreamSchemaError("Nanoka manifest has no valid live HSR version")
    return LiveManifest(source=document.source().model_copy(update={"extraction": "json"}), version=live)


def parse_catalog(document: Document) -> RawCatalog:
    """Validate catalog identities before using them to join editorial references."""
    payload = json.loads(document.html)
    if not isinstance(payload, dict) or not payload:
        raise UpstreamSchemaError("Nanoka catalog must be a nonempty ID-keyed mapping")
    records = {}
    for key, value in payload.items():
        if not str(key).isdigit() or not isinstance(value, dict) or not isinstance(value.get("en"), str):
            raise UpstreamSchemaError(f"Invalid Nanoka catalog identity: {key!r}")
        if value.get("id") not in {None, int(key), str(key)}:
            raise UpstreamSchemaError(f"Conflicting Nanoka catalog ID: {key}")
        records[int(key)] = {**value, "id": int(key)}
    return RawCatalog(source=document.source().model_copy(update={"extraction": "json"}), records=records)


class RawNanokaClient(GameClient):
    """Fetch only the live manifest and the three catalogs needed for guide identities."""

    def __init__(
        self,
        *,
        cache_dir: str | Path | None,
        timeout: float,
        request_interval: float,
        max_response_bytes: int,
        transport: PageTransport | None,
    ) -> None:
        super().__init__(
            GAME,
            set(RESOURCES),
            cache_dir=cache_dir,
            timeout=timeout,
            request_interval=request_interval,
            max_response_bytes=max_response_bytes,
            transport=transport
            or JSONTransport(
                timeout, request_interval, max_response_bytes, origin="https://static.nanoka.cc"
            ),
        )
        self._owns_transport = transport is None

    async def index(self, *, force_new: bool = False) -> NanokaIndex:
        """Resolve live at load time and cache catalogs under that exact version."""
        manifest = await self._load("nanoka_manifest", MANIFEST_URL, LiveManifest, parse_manifest, force_new)
        version = manifest.version

        async def catalog(kind: str) -> RawCatalog:
            """Keep individual catalogs independently cached and coalesced."""
            return await self._load(
                f"nanoka_catalogs/{version.replace('.', '-')}-{kind}",
                f"{BASE_URL}/{version}/{kind}.json",
                RawCatalog,
                parse_catalog,
                force_new,
            )

        characters, cones, relics = await asyncio.gather(
            catalog("character"), catalog("lightcone"), catalog("relicset")
        )
        return NanokaIndex(
            version=version,
            provenance=NanokaSource(
                version=version,
                sources=[manifest.source, characters.source, cones.source, relics.source],
            ),
            characters=characters.records,
            light_cones=cones.records,
            relic_sets=relics.records,
        )
