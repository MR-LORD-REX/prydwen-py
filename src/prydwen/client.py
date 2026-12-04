"""Game entry points and cache utilities independent of any game's data API."""

from pathlib import Path

from .core.cache import clear_game_cache, default_root
from .games.endfield.client import EndfieldClient
from .games.endfield.endpoints import CACHE_RESOURCES as ENDFIELD_RESOURCES
from .games.endfield.endpoints import GAME as ENDFIELD_GAME
from .games.star_rail.client import StarRailClient
from .games.star_rail.endpoints import CACHE_RESOURCES as STAR_RAIL_RESOURCES
from .games.star_rail.endpoints import GAME as STAR_RAIL_GAME

GAMES = {ENDFIELD_GAME: ENDFIELD_RESOURCES, STAR_RAIL_GAME: STAR_RAIL_RESOURCES}


class Prydwen:
    """Expose game constructors and common maintenance operations."""

    Endfield = EndfieldClient
    StarRail = StarRailClient

    @staticmethod
    async def clear_cache(
        game: str | None = None,
        *,
        resource: str | None = None,
        cache_dir: str | Path | None = None,
    ) -> None:
        """Clear known game/resource caches beneath the configured root.

        Args:
            game: 'arknights-endfield', 'star-rail', or None for all supported games.
            resource: Optional section key or 'character_builds' for all character guides.
            cache_dir: Root override; defaults to CWD/.prywen_cache.
        Raises:
            ValueError: If a game or resource is not supported.
            CacheError: If a target escapes the cache root or deletion fails.
        """
        if game is not None and game not in GAMES:
            raise ValueError(f"Unsupported game: {game}")
        targets = {game: GAMES[game]} if game is not None else GAMES
        if resource is not None:
            targets = {key: resources for key, resources in targets.items() if resource in resources}
            if not targets:
                raise ValueError(f"Unsupported resource: {resource}")
        for key, resources in targets.items():
            await clear_game_cache(default_root(cache_dir), key, set(resources), resource)
