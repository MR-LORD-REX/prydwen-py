"""Prydwen routes and separately registered Star Rail cache groups."""

from typing import Final

GAME: Final = "star-rail"
BASE_URL: Final = "https://www.prydwen.gg/star-rail"
RESOURCES: Final = {
    "characters": "characters",
    "light_cones": "light-cones",
    "relic_sets": "relic-sets",
    "banners": "banners",
    "codes": "codes",
    "tier_list": "tier-list",
}
CACHE_RESOURCES: Final = {
    *RESOURCES,
    "character_builds",
    "light_cone_details",
    "relic_details",
    "used_by",
    "nanoka_manifest",
    "nanoka_catalogs",
}


def resource_url(resource: str) -> str:
    """Return a known section URL; entity URLs are discovered in the catalog."""
    return f"{BASE_URL}/{RESOURCES[resource]}"


def used_by_url(kind: str, identifier: str) -> str:
    """Return the public endpoint used by Prydwen's gear detail component."""
    folder = "light-cones" if kind == "light_cone" else "relic-sets"
    return f"https://www.prydwen.gg/api/star-rail/{folder}/{identifier}/characters"
