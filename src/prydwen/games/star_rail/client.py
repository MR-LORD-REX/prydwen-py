"""Public asynchronous Star Rail methods and replaceable raw Nanoka enrichment."""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence
from contextlib import AsyncExitStack
from functools import partial
from pathlib import Path
from types import TracebackType
from typing import Any, Literal, Self, TypeVar

from prydwen.core.client import GameClient
from prydwen.core.models import Model
from prydwen.core.transport import JSONTransport, PageTransport
from prydwen.exceptions import NotFoundError, UpstreamSchemaError
from prydwen.parsing.document import Document

from .build_text import concise_build
from .endpoints import CACHE_RESOURCES, GAME, resource_url, used_by_url
from .identity import normalize_name
from .models.banners import AllBanners, BannerType, Region
from .models.builds import CharacterBuild
from .models.catalogs import (
    AllCharacters,
    AllLightCones,
    AllRelicSets,
    Character,
    LightCone,
    RelicSet,
    UsedByCharacters,
)
from .models.codes import RedeemCodes
from .models.common import Identifier, ReviewInfo, ReviewStatus, StarRailDataset
from .models.tiers import ModeTierList, TierLists
from .nanoka import RawNanokaClient
from .parsers.banners import parse_banners
from .parsers.builds import parse_character_build
from .parsers.catalogs import parse_characters, parse_light_cones, parse_relic_sets
from .parsers.codes import parse_codes
from .parsers.details import parse_light_cone, parse_relic_set, parse_used_by
from .parsers.tiers import parse_tiers

Entity = TypeVar("Entity", bound=Model)
Output = TypeVar("Output", bound=StarRailDataset)


class StarRailClient(GameClient):
    """Access HSR guides, gear details, tiers, banners, and codes with live game identities.

    Args:
        cache_dir: Cache root, defaulting to CWD/.prywen_cache.
        timeout: Positive network timeout in seconds.
        request_interval: Minimum request interval per owned transport, default 10 seconds.
        max_response_bytes: Maximum decoded response body size.
        transport: Caller-owned Prydwen transport, supporting HTML and public JSON endpoints.
        nanoka_transport: Caller-owned transport for raw Nanoka JSON documents.
    """

    def __init__(
        self,
        *,
        cache_dir: str | Path | None = None,
        timeout: float = 30,
        request_interval: float = 10,
        max_response_bytes: int = 8_000_000,
        transport: PageTransport | None = None,
        nanoka_transport: PageTransport | None = None,
    ) -> None:
        super().__init__(
            GAME,
            set(CACHE_RESOURCES),
            cache_dir=cache_dir,
            timeout=timeout,
            request_interval=request_interval,
            max_response_bytes=max_response_bytes,
            transport=transport,
        )
        self._json_transport = transport or JSONTransport(timeout, request_interval, max_response_bytes)
        self._owns_json = transport is None
        self._nanoka = RawNanokaClient(
            cache_dir=cache_dir,
            timeout=timeout,
            request_interval=request_interval,
            max_response_bytes=max_response_bytes,
            transport=nanoka_transport,
        )
        self._providers = AsyncExitStack()

    async def __aenter__(self) -> Self:
        """Open owned transports; no catalog or game-data requests occur until needed."""
        await super().__aenter__()
        try:
            await self._providers.enter_async_context(self._nanoka)
            if self._owns_json and isinstance(self._json_transport, JSONTransport):
                self._providers.push_async_callback(self._json_transport.close)
                await self._json_transport.start()
        except BaseException:
            await self._providers.aclose()
            await super().__aexit__(*sys.exc_info())
            raise
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close all owned resources while keeping injected transports caller-owned."""
        try:
            await self._providers.aclose()
        finally:
            await super().__aexit__(exc_type, exc_value, traceback)

    async def _enriched(
        self,
        resource: str,
        url: str,
        model: type[Output],
        parser: Callable[..., Output],
        force_new: bool,
        *,
        transport: PageTransport | None = None,
        transform: Callable[[Output], Output] | None = None,
    ) -> Output:
        """Fetch enrichment only after the shared loader has established a cache miss."""

        async def prepare() -> Callable[[Document], Output]:
            """Bind a live snapshot to a pure parser, keeping provider IO outside parsing."""
            index = await self._nanoka.index(force_new=force_new)
            return partial(parser, nanoka=index)

        return await self._load(
            resource, url, model, None, force_new, prepare=prepare, transport=transport, transform=transform
        )

    @staticmethod
    def _validate_identifier(identifier: str | int) -> None:
        """Validate IDs before catalog retrieval; bools must not masquerade as numeric IDs."""
        if (
            isinstance(identifier, bool)
            or not isinstance(identifier, (str, int))
            or (isinstance(identifier, str) and not identifier.strip())
            or (isinstance(identifier, int) and identifier <= 0)
        ):
            raise ValueError("identifier must be a nonempty source slug, name, or positive official ID")

    @staticmethod
    def _lookup(identifier: str | int, entries: Sequence[Entity], url: str) -> Entity:
        """Require a unique slug/name/official-ID match instead of guessing a source form."""
        key = normalize_name(str(identifier))
        matches = []
        for entry in entries:
            names = [
                str(getattr(entry, "identifier", "")),
                str(getattr(entry, "name", "")),
                *getattr(entry, "aliases", []),
            ]
            official = [getattr(entry, "official_id", None), *getattr(entry, "alternate_ids", [])]
            if any(key == normalize_name(name) for name in names) or any(
                value is not None and normalize_name(str(value)) == key for value in official
            ):
                matches.append(entry)
        if len(matches) > 1:
            raise ValueError(f"Ambiguous identifier {identifier!r}; use an exact form slug or official ID")
        if not matches:
            raise NotFoundError(f"{url}#{identifier}", 404)
        return matches[0]

    @staticmethod
    def _identifiers(entries: Sequence[Any]) -> list[Identifier]:
        """Project catalog identities without removing official IDs or form aliases."""
        return [
            Identifier(
                name=entry.name,
                identifier=entry.identifier,
                official_id=entry.official_id,
                alternate_ids=getattr(entry, "alternate_ids", []),
            )
            for entry in entries
        ]

    async def characters(self, *, force_new: bool = False) -> AllCharacters:
        """Retrieve every source character form with live official IDs.

        Args:
            force_new: Refresh the index and live identity catalogs on a cache miss.
        Returns:
            AllCharacters with source order, identities, and provenance.
        Raises:
            PrydwenError: If lifecycle, retrieval, parsing, or caching fails.
        """
        return await self._enriched(
            "characters", resource_url("characters"), AllCharacters, parse_characters, force_new
        )

    async def list_characters(self, *, force_new: bool = False) -> list[Identifier]:
        """List character forms and official IDs.

        Args:
            force_new: Refresh the character index.
        Returns:
            Name, slug, official ID, and same-path protagonist aliases per entry.
        Raises:
            PrydwenError: If data retrieval fails.
        """
        return self._identifiers((await self.characters(force_new=force_new)).characters)

    async def get_character(self, identifier: str | int, *, force_new: bool = False) -> Character:
        """Resolve one character summary without fetching its build page.

        Args:
            identifier: Source slug, unambiguous name, or official game ID.
            force_new: Refresh the index before lookup.
        Returns:
            The matching character form.
        Raises:
            ValueError: If the identifier is invalid or ambiguous.
            NotFoundError: If no source character matches.
            PrydwenError: If data retrieval fails.
        """
        self._validate_identifier(identifier)
        return self._lookup(
            identifier, (await self.characters(force_new=force_new)).characters, resource_url("characters")
        )

    async def character_build(
        self,
        identifier: str | int,
        detailed: bool = True,
        *,
        force_new: bool = False,
        review_done: bool = False,
        review: ReviewInfo | Mapping[str, Any] | None = None,
    ) -> CharacterBuild:
        """Retrieve the full renderer-facing character guide.

        Args:
            identifier: Source form slug, unambiguous name, or official ID.
            detailed: Keep full prose; False removes narrative sections and kit descriptions while
                retaining every structured record, equipment condition, and qualified stat note.
            force_new: Refresh this guide and its live identity enrichment.
            review_done: Persist review metadata before returning this guide.
            review: Optional review fields overriding reviewed/maintainer/current UTC time/None defaults.
        Returns:
            CharacterBuild with all source tabs, a complete profile, observed analytics, equipment,
            stats, investment, editorial synergies, and mode-specific teams.
        Raises:
            ValueError: If the identifier is invalid/ambiguous or review is invalid/provided without review_done.
            TypeError: If a flag is not a bool or review is not a mapping or ReviewInfo.
            NotFoundError: If the character is absent from the index.
            PrydwenError: If retrieval or source validation fails.
        """
        self._validate_identifier(identifier)
        if not all(isinstance(flag, bool) for flag in (detailed, force_new, review_done)):
            raise TypeError("detailed, force_new, and review_done must be bools")
        if review is not None and not review_done:
            raise ValueError("review requires review_done=True")
        review_info = None
        if review_done:
            overrides: Mapping[str, Any]
            if isinstance(review, ReviewInfo):
                overrides = review.model_dump(exclude_unset=True)
            elif review is None:
                overrides = {}
            elif isinstance(review, Mapping):
                overrides = review
            else:
                raise TypeError("review must be a mapping or ReviewInfo")
            review_info = ReviewInfo.model_validate(
                {
                    "status": ReviewStatus.REVIEWED,
                    "reviewer": "maintainer",
                    "reviewed_at": self._now(),
                    "note": None,
                    **overrides,
                }
            )

        def update_review(build: CharacterBuild) -> CharacterBuild:
            """Attach validated metadata to the full guide before any cache write or projection."""
            return build.model_copy(update={"review": review_info})

        character = await self.get_character(identifier)
        data = await self._enriched(
            f"character_builds/{character.slug}",
            str(character.page_url),
            CharacterBuild,
            partial(parse_character_build, expected_identifier=character.slug),
            force_new,
            transform=update_review if review_done else None,
        )
        return data if detailed else concise_build(data)

    async def light_cones(self, *, force_new: bool = False) -> AllLightCones:
        """Retrieve the Light Cone summary catalog.

        Args:
            force_new: Refresh the index.
        Returns:
            AllLightCones with names, source URLs, and official IDs.
        Raises:
            PrydwenError: If retrieval fails.
        """
        return await self._enriched(
            "light_cones", resource_url("light_cones"), AllLightCones, parse_light_cones, force_new
        )

    async def list_light_cones(self, *, force_new: bool = False) -> list[Identifier]:
        """List names, slugs, and official IDs without fetching individual detail pages.

        Args:
            force_new: Refresh the catalog.
        Returns:
            A source-ordered list of Light Cone identities.
        Raises:
            PrydwenError: If retrieval fails.
        """
        return self._identifiers((await self.light_cones(force_new=force_new)).light_cones)

    async def _used_by(self, kind: str, slug: str, force_new: bool) -> UsedByCharacters:
        """Cache the recommendation endpoint declared by a gear detail component."""
        return await self._enriched(
            f"used_by/{kind.replace('_', '-')}-{slug}",
            used_by_url(kind, slug),
            UsedByCharacters,
            parse_used_by,
            force_new,
            transport=self._json_transport,
        )

    async def get_light_cone(self, identifier: str | int, *, force_new: bool = False) -> LightCone:
        """Retrieve this cone's own stats, effects, and recommended characters.

        Args:
            identifier: Source slug, unambiguous name, or official ID.
            force_new: Refresh the detail page and its recommendation endpoint.
        Returns:
            LightCone with maximum-level stats, exact effect prose, and used_by provenance.
        Raises:
            ValueError: If the identifier is invalid or ambiguous.
            NotFoundError: If no cone matches the catalog.
            PrydwenError: If retrieval or parsing fails.
        """
        self._validate_identifier(identifier)
        if not isinstance(force_new, bool):
            raise TypeError("force_new must be a bool")
        reference = self._lookup(
            identifier, (await self.light_cones()).light_cones, resource_url("light_cones")
        )

        async def prepare() -> Callable[[Document], LightCone]:
            """Only load relationships when the complete detail cache needs rebuilding."""
            used_by = await self._used_by("light_cone", reference.identifier, force_new)
            return partial(parse_light_cone, reference=reference, used_by=used_by)

        return await self._load(
            f"light_cone_details/{reference.identifier}",
            str(reference.page_url),
            LightCone,
            None,
            force_new,
            prepare=prepare,
        )

    async def _sets(self, force_new: bool) -> AllRelicSets:
        """Share one source index between the separate relic and planar APIs."""
        return await self._enriched(
            "relic_sets", resource_url("relic_sets"), AllRelicSets, parse_relic_sets, force_new
        )

    async def list_relics(self, *, force_new: bool = False) -> list[Identifier]:
        """List Cavern Relic sets.

        Args:
            force_new: Refresh the shared set index.
        Returns:
            Identities for Cavern Relics only.
        Raises:
            PrydwenError: If retrieval fails.
        """
        return self._identifiers(
            [entry for entry in (await self._sets(force_new)).relic_sets if entry.kind == "relic"]
        )

    async def list_planars(self, *, force_new: bool = False) -> list[Identifier]:
        """List Planar Ornament sets.

        Args:
            force_new: Refresh the shared set index.
        Returns:
            Identities for Planar Ornaments only.
        Raises:
            PrydwenError: If retrieval fails.
        """
        return self._identifiers(
            [entry for entry in (await self._sets(force_new)).relic_sets if entry.kind == "planar"]
        )

    async def _get_set(
        self, identifier: str | int, kind: Literal["relic", "planar"], force_new: bool
    ) -> RelicSet:
        """Validate the requested set category before fetching a detail page."""
        self._validate_identifier(identifier)
        if not isinstance(force_new, bool):
            raise TypeError("force_new must be a bool")
        entries = [entry for entry in (await self._sets(False)).relic_sets if entry.kind == kind]
        reference = self._lookup(identifier, entries, resource_url("relic_sets"))

        async def prepare() -> Callable[[Document], RelicSet]:
            """Bind explicit recommendations to the pure set-detail parser."""
            used_by = await self._used_by("relic", reference.identifier, force_new)
            return partial(parse_relic_set, reference=reference, used_by=used_by)

        return await self._load(
            f"relic_details/{reference.identifier}",
            str(reference.page_url),
            RelicSet,
            None,
            force_new,
            prepare=prepare,
        )

    async def get_relic(self, identifier: str | int, *, force_new: bool = False) -> RelicSet:
        """Retrieve a Cavern Relic's detail-page bonuses and recommended characters.

        Args:
            identifier: Source slug, unambiguous name, or official set ID.
            force_new: Refresh this detail and its recommendations.
        Returns:
            A Cavern Relic set with its two- and four-piece effects.
        Raises:
            NotFoundError: If the ID is missing or belongs to a planar.
            ValueError: If the identifier is invalid or ambiguous.
            PrydwenError: If retrieval fails.
        """
        return await self._get_set(identifier, "relic", force_new)

    async def get_planar(self, identifier: str | int, *, force_new: bool = False) -> RelicSet:
        """Retrieve a Planar Ornament's detail-page bonus and recommended characters.

        Args:
            identifier: Source slug, unambiguous name, or official set ID.
            force_new: Refresh this detail and its recommendations.
        Returns:
            A Planar Ornament set with its two-piece effect.
        Raises:
            NotFoundError: If the ID is missing or belongs to a Cavern Relic.
            ValueError: If the identifier is invalid or ambiguous.
            PrydwenError: If retrieval fails.
        """
        return await self._get_set(identifier, "planar", force_new)

    async def _tier(self, mode: Literal["moc", "pf", "as_"], force_new: bool) -> ModeTierList:
        """Project one mode after loading the complete shared tier dataset."""
        data = await self._enriched("tier_list", resource_url("tier_list"), TierLists, parse_tiers, force_new)
        selected = getattr(data, mode)
        if selected is None:
            raise UpstreamSchemaError(f"Source page does not publish {mode} rankings")
        return ModeTierList(
            **selected.model_dump(round_trip=True),
            source=data.source,
            diagnostics=data.diagnostics,
            nanoka=data.nanoka,
            delivery=data.delivery,
        )

    async def moc_tierlist(self, *, force_new: bool = False) -> ModeTierList:
        """Retrieve Memory of Chaos tiers.

        Args:
            force_new: Refresh the shared tier-list page.
        Returns:
            MOC rankings, roles, tags, marks, and official character identities.
        Raises:
            PrydwenError: If rankings cannot be retrieved or validated.
        """
        return await self._tier("moc", force_new)

    async def pf_tierlist(self, *, force_new: bool = False) -> ModeTierList:
        """Retrieve Pure Fiction tiers.

        Args:
            force_new: Refresh the shared tier-list page.
        Returns:
            PF rankings with the source role and tier layout.
        Raises:
            PrydwenError: If rankings cannot be retrieved or validated.
        """
        return await self._tier("pf", force_new)

    async def as_tierlist(self, *, force_new: bool = False) -> ModeTierList:
        """Retrieve Apocalyptic Shadow tiers.

        Args:
            force_new: Refresh the shared tier-list page.
        Returns:
            AS rankings with the source role and tier layout.
        Raises:
            PrydwenError: If rankings cannot be retrieved or validated.
        """
        return await self._tier("as_", force_new)

    async def banners(self, banner_type: BannerType = "both", *, force_new: bool = False) -> AllBanners:
        """Retrieve source banners and regional schedules.

        Args:
            banner_type: 'character', 'light_cone', or 'both'.
            force_new: Refresh the banner page.
        Returns:
            AllBanners preserving declared groups and inconsistent source dates with diagnostics.
        Raises:
            ValueError: If banner_type is unsupported.
            PrydwenError: If retrieval fails.
        """
        if banner_type not in {"character", "light_cone", "both"}:
            raise ValueError("banner_type must be 'character', 'light_cone', or 'both'")
        data = await self._enriched("banners", resource_url("banners"), AllBanners, parse_banners, force_new)
        return (
            data
            if banner_type == "both"
            else data.model_copy(
                update={"banners": [banner for banner in data.banners if banner.banner_type == banner_type]}
            )
        )

    async def current_banners(
        self, banner_type: BannerType = "both", *, region: Region = "asia", force_new: bool = False
    ) -> AllBanners:
        """Filter current source banners using the requested regional schedule at read time.

        Args:
            banner_type: 'character', 'light_cone', or 'both'.
            region: 'asia', 'eu', or 'na'.
            force_new: Refresh the shared banner page.
        Returns:
            Current banners, retaining source grouping when dates remain unknown.
        Raises:
            ValueError: If a filter is unsupported.
            PrydwenError: If retrieval fails.
        """
        if region not in {"asia", "eu", "na"}:
            raise ValueError("region must be 'asia', 'eu', or 'na'")
        data = await self.banners(banner_type, force_new=force_new)
        now = self._now()
        return data.model_copy(
            update={
                "banners": [
                    banner
                    for banner in data.banners
                    if banner.section == "current"
                    and not any(
                        schedule.region == region and schedule.status(now) in {"ended", "upcoming"}
                        for schedule in banner.schedules
                    )
                ]
            }
        )

    async def upcoming_banners(
        self, banner_type: BannerType = "both", *, region: Region = "asia", force_new: bool = False
    ) -> AllBanners:
        """Filter upcoming and teased source banners using regional schedules.

        Args:
            banner_type: 'character', 'light_cone', or 'both'.
            region: 'asia', 'eu', or 'na'.
            force_new: Refresh the shared banner page.
        Returns:
            Upcoming and teased banners, excluding reliably started schedules.
        Raises:
            ValueError: If a filter is unsupported.
            PrydwenError: If retrieval fails.
        """
        if region not in {"asia", "eu", "na"}:
            raise ValueError("region must be 'asia', 'eu', or 'na'")
        data = await self.banners(banner_type, force_new=force_new)
        now = self._now()
        return data.model_copy(
            update={
                "banners": [
                    banner
                    for banner in data.banners
                    if banner.section in {"upcoming", "teased"}
                    and not any(
                        schedule.region == region and schedule.status(now) in {"ended", "current"}
                        for schedule in banner.schedules
                    )
                ]
            }
        )

    async def redeem_codes(self, *, force_new: bool = False) -> RedeemCodes:
        """Retrieve active source codes and rewards, applying known expiry on every read.

        Args:
            force_new: Refresh the codes page.
        Returns:
            Active codes with official redemption URLs and exact source rewards.
        Raises:
            PrydwenError: If retrieval or parsing fails.
        """
        data = await self._load("codes", resource_url("codes"), RedeemCodes, parse_codes, force_new)
        now = self._now()
        return data.model_copy(update={"codes": [code for code in data.codes if code.is_active(now)]})
