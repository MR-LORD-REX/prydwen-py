"""Decode the supported JSON subset of Next.js inline frames without execution."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any

from bs4 import BeautifulSoup


def inline_records(soup: BeautifulSoup) -> list[Any]:
    """Join literal text frames and decode only complete JSON Flight records."""
    chunks: list[str] = []
    prefix = "self.__next_f.push("
    decoder = json.JSONDecoder()
    for script in soup.find_all("script"):
        source = script.get_text().strip()
        if not source.startswith(prefix):
            continue
        try:
            frame, _ = decoder.raw_decode(source[len(prefix) :])
        except (ValueError, RecursionError):
            continue
        if isinstance(frame, list) and len(frame) == 2 and frame[0] == 1 and isinstance(frame[1], str):
            chunks.append(frame[1])
    stream = "".join(chunks).encode("utf-8", errors="replace")
    if len(stream) > 8_000_000:
        return []
    records: list[Any] = []
    offset = 0
    for _ in range(50_000):
        while offset < len(stream) and stream[offset : offset + 1] in {b"\n", b"\r"}:
            offset += 1
        if offset >= len(stream):
            break
        match = re.compile(rb"[0-9a-f]*:").match(stream, offset)
        if match is None:
            break
        offset = match.end()
        text_header = re.compile(rb"T([0-9a-f]+),").match(stream, offset)
        if text_header is not None:
            offset = text_header.end() + int(text_header.group(1), 16)
            continue
        line_end = stream.find(b"\n", offset)
        if line_end < 0:
            line_end = len(stream)
        try:
            records.append(json.loads(stream[offset:line_end]))
        except (ValueError, RecursionError):
            pass
        offset = line_end + 1
    return records


def collection(records: list[Any], key: str, required_keys: set[str]) -> list[dict[str, Any]] | None:
    """Find a named array with the expected record shape within bounded JSON."""
    pending = [(record, 0) for record in records]
    visited = 0
    while pending and visited < 100_000:
        value, depth = pending.pop()
        visited += 1
        if depth > 60:
            continue
        if isinstance(value, dict):
            candidate = value.get(key)
            if isinstance(candidate, list) and all(
                isinstance(item, dict) and required_keys <= item.keys() for item in candidate
            ):
                return candidate
            pending.extend((child, depth + 1) for child in value.values() if isinstance(child, (dict, list)))
        elif isinstance(value, list):
            pending.extend((child, depth + 1) for child in value if isinstance(child, (dict, list)))
    return None


def mapping(records: list[Any], predicate: Callable[[dict[str, Any]], bool]) -> dict[str, Any] | None:
    """Find a semantically identified mapping without relying on Flight record numbers."""
    pending = [(record, 0) for record in reversed(records)]
    visited = 0
    while pending and visited < 100_000:
        value, depth = pending.pop()
        visited += 1
        if depth > 60:
            continue
        if isinstance(value, dict):
            if predicate(value):
                return value
            pending.extend((child, depth + 1) for child in reversed(list(value.values())))
        elif isinstance(value, list):
            pending.extend((child, depth + 1) for child in reversed(value))
    return None
