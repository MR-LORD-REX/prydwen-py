import asyncio
import json
from datetime import timedelta

import pytest
from pydantic import ValidationError

from prydwen import Prydwen
from prydwen.core import cache as cache_module
from prydwen.core.cache import checksum
from prydwen.exceptions import CacheWriteError
from prydwen.games.star_rail.models import CharacterBuild, ReviewInfo

from .conftest import CAPTURE_TIME

REVIEW_TIME = CAPTURE_TIME + timedelta(days=1)
RESOURCE = "character_builds/acheron"


@pytest.mark.parametrize("cached", [False, True])
@pytest.mark.parametrize("force_new", [False, True])
async def test_review_saved_once_before_return_for_cached_or_new_build(
    hsr_transports, tmp_path, monkeypatch, cached, force_new
):
    pages, nanoka = hsr_transports
    expected = {
        "status": "reviewed",
        "reviewer": "maintainer",
        "reviewed_at": REVIEW_TIME.isoformat().replace("+00:00", "Z"),
        "note": None,
    }
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        monkeypatch.setattr(client, "_now", lambda: REVIEW_TIME)
        if cached:
            draft = await client.character_build("acheron")
            assert draft.review == ReviewInfo()
        requests = pages.calls.copy(), nanoka.calls.copy()
        original_write = client._cache.write
        writes = []

        async def record_write(resource, data, generation=None):
            if resource == RESOURCE:
                writes.append(data.review.model_dump(mode="json"))
                assert data.detailed
            return await original_write(resource, data, generation)

        monkeypatch.setattr(client._cache, "write", record_write)
        result = await client.character_build(1308, detailed=False, force_new=force_new, review_done=True)
        assert result.review.model_dump(mode="json") == expected
        assert result.delivery.from_cache == (cached and not force_new)
        assert not result.detailed and writes == [expected]
        envelope = json.loads(client._cache.path(RESOURCE).read_text(encoding="utf-8"))
        assert envelope["data"]["review"] == expected
        assert envelope["data"]["detailed"]
        assert envelope["payload_sha256"] == checksum(envelope["data"])
        metadata = json.loads(client._cache.path("metadata").read_text(encoding="utf-8"))
        assert metadata["resources"][RESOURCE]["fingerprint"] == envelope["payload_sha256"]
        if cached and not force_new:
            assert (pages.calls, nanoka.calls) == requests
        monkeypatch.setattr(client, "_now", lambda: REVIEW_TIME + timedelta(days=2))
        ordinary = await client.character_build("acheron")
        assert ordinary.review == result.review and ordinary.delivery.from_cache
        assert writes == [expected]
    requests = pages.calls.copy(), nanoka.calls.copy()
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as other:
        saved = await other.character_build("Acheron")
        assert saved.review.model_dump(mode="json") == expected and saved.delivery.from_cache
    assert (pages.calls, nanoka.calls) == requests


@pytest.mark.parametrize("as_model", [False, True])
async def test_custom_review_fields_and_notes_survive_concise_output(
    hsr_transports, tmp_path, monkeypatch, as_model
):
    pages, nanoka = hsr_transports
    note = (
        "Checked the skill priority and every Light Cone recommendation against the current guide. "
        "Validated all equipment alternatives and specialist conditions with the maintainer. "
        "Confirmed that each analytics team retains its original ranking and game mode. "
        "Retained all review findings for the next rendering update."
    )
    overrides = {"reviewer": "Sneha", "note": note}
    review = ReviewInfo(**overrides) if as_model else overrides
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        monkeypatch.setattr(client, "_now", lambda: REVIEW_TIME)
        concise = await client.character_build("acheron", detailed=False, review_done=True, review=review)
        assert concise.review.status == "reviewed" and concise.review.reviewer == "Sneha"
        assert concise.review.reviewed_at == REVIEW_TIME and concise.review.note == note
        full = await client.character_build("acheron")
        assert full.review == concise.review and full.delivery.from_cache


async def test_explicit_review_status_timestamp_and_null_values_are_respected(hsr_transports, tmp_path):
    pages, nanoka = hsr_transports
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        result = await client.character_build(
            "acheron",
            review_done=True,
            review={"status": "draft", "reviewer": None, "reviewed_at": REVIEW_TIME.isoformat()},
        )
        assert result.review == ReviewInfo(status="draft", reviewer=None, reviewed_at=REVIEW_TIME)
        result = await client.character_build("acheron", review_done=True, review={"reviewed_at": None})
        assert result.review.status == "reviewed" and result.review.reviewed_at is None


async def test_failed_review_write_preserves_previous_cache(hsr_transports, tmp_path, monkeypatch):
    pages, nanoka = hsr_transports
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        draft = await client.character_build("acheron")
        target = client._cache.path(RESOURCE)
        original = target.read_bytes()
        requests = pages.calls.copy(), nanoka.calls.copy()
        write = cache_module.atomic_json

        def fail_build_write(path, payload):
            if path == target:
                raise OSError("disk full")
            write(path, payload)

        monkeypatch.setattr(cache_module, "atomic_json", fail_build_write)
        with pytest.raises(CacheWriteError, match="disk full"):
            await client.character_build("acheron", review_done=True)
        assert target.read_bytes() == original
        assert (await client.character_build("acheron")).review == draft.review
        assert (pages.calls, nanoka.calls) == requests


async def test_cache_clear_invalidates_pending_review_write(hsr_transports, tmp_path, monkeypatch):
    pages, nanoka = hsr_transports
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        await client.character_build("acheron")
        entered, release = asyncio.Event(), asyncio.Event()
        original_write = client._cache.write

        async def delayed_write(resource, data, generation=None):
            if resource == RESOURCE:
                entered.set()
                await release.wait()
            return await original_write(resource, data, generation)

        monkeypatch.setattr(client._cache, "write", delayed_write)
        updating = asyncio.create_task(client.character_build("acheron", review_done=True))
        try:
            await asyncio.wait_for(entered.wait(), timeout=5)
            await Prydwen.clear_cache("star-rail", resource="character_builds", cache_dir=tmp_path)
        finally:
            release.set()
            await updating
        assert not client._cache.path(RESOURCE).exists()


@pytest.mark.parametrize(
    "kwargs,error",
    [
        ({"review_done": 1}, TypeError),
        ({"review_done": "true"}, TypeError),
        ({"review": {"note": "missing flag"}}, ValueError),
        ({"review_done": True, "review": "maintainer"}, TypeError),
        ({"review_done": True, "review": {"status": "invalid"}}, ValidationError),
        ({"review_done": True, "review": {"reviewed_at": "invalid"}}, ValidationError),
        ({"review_done": True, "review": {"statues": "reviewed"}}, ValidationError),
    ],
)
async def test_invalid_review_arguments_fail_before_network(hsr_transports, tmp_path, kwargs, error):
    pages, nanoka = hsr_transports
    async with Prydwen.StarRail(cache_dir=tmp_path, transport=pages, nanoka_transport=nanoka) as client:
        with pytest.raises(error):
            await client.character_build("acheron", **kwargs)
    assert not pages.calls and not nanoka.calls


def test_existing_approved_review_json_remains_readable(hsr_document, nanoka_index):
    from prydwen.games.star_rail.parsers.builds import parse_character_build

    build = parse_character_build(hsr_document("characters-acheron.html.gz"), nanoka=nanoka_index)
    payload = build.model_dump(mode="json", round_trip=True)
    payload["review"] = {"status": "approved", "reviewer": "maintainer", "reviewed_at": None, "note": None}
    assert CharacterBuild.model_validate(payload).review.status == "approved"
