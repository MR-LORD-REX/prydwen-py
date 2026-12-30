"""Visible redeem codes and rewards with read-time expiry evaluation."""

from datetime import date, datetime
from urllib.parse import quote

from pydantic import AwareDatetime, computed_field

from prydwen.core.models import AssetLink, Model

from .common import StarRailDataset


class RewardItem(Model):
    """One source-listed redemption reward, such as Stellar Jade or Fuel.

    Attributes:
        name: Source reward-item name without the separately parsed quantity.
        quantity: Published item count, or ``None`` when the amount is unknown;
            an absent quantity is not inferred to be zero or one.
        source_id: Prydwen reward identifier from embedded data, if available;
            it is not asserted to be an official in-game item ID.
        icon: Observed source reward image reference, if supplied; the image
            is not downloaded as part of parsing.
    """

    name: str
    quantity: int | None
    source_id: str | None = None
    icon: AssetLink | None = None


class RedeemCode(Model):
    """A source-listed redemption code with rewards and known expiry information.

    An active listing with no known expiry does not guarantee acceptance by
    the game's redemption service. Hidden source records are excluded before
    constructing the parsed collection.

    Attributes:
        code: Exact published redemption code, preserving its case and spelling.
        source_id: Prydwen code-record identifier, if exposed by embedded data;
            this is separate from the redeemable ``code`` string.
        added_on: Source date when the code was added, or ``None`` if absent;
            it is not inferred to be the code's activation date.
        expires_at: Known timezone-aware expiry instant, or ``None`` if the
            source provides no expiry. Activity ends at this instant.
        expiry_timezone: Source timezone label accompanying expiry metadata,
            if any; it is preserved separately from ``expires_at``'s offset.
        manually_expired: Whether the source explicitly marked this code as
            expired; this overrides an active listing during activity checks.
        source_state: Source listing state, normally ``active`` or ``expired``.
            This records the captured page state rather than current activity.
        group: Source display-group key or embedded program identifier, if
            available; not a normalized event name or official reward ID.
        rewards: Structured source reward items in published order, preserving
            unknown quantities rather than inventing values.
        legacy_rewards_text: Older free-text reward description, if supplied;
            retained alongside structured rewards without interpreting it.
        redeem_url: Computed official HoYoverse Star Rail redemption URL with
            the exact code safely encoded as the ``code`` query parameter.
    """

    code: str
    source_id: str | None = None
    added_on: date | None = None
    expires_at: AwareDatetime | None = None
    expiry_timezone: str | None = None
    manually_expired: bool = False
    source_state: str
    group: str | None = None
    rewards: list[RewardItem]
    legacy_rewards_text: str | None = None

    @computed_field
    @property
    def redeem_url(self) -> str:
        """Return the official redemption page with the exact code safely encoded."""
        return "https://hsr.hoyoverse.com/gift?code=" + quote(self.code, safe="")

    def is_active(self, at: datetime) -> bool:
        """Apply known expiry information to the captured source listing.

        Args:
            at: Timezone-aware instant at which to evaluate the code.

        Returns:
            Whether the captured source lists the code as active and neither
            manual expiry nor a known expiry instant rules it out. An unknown
            expiry does not by itself invalidate an active listing.

        Raises:
            ValueError: If ``at`` is not timezone-aware.
        """
        if at.tzinfo is None or at.utcoffset() is None:
            raise ValueError("at must be timezone-aware")
        if self.manually_expired or self.source_state == "expired":
            return False
        if self.expires_at is not None and at >= self.expires_at:
            return False
        return self.source_state == "active"


class RedeemCodes(StarRailDataset):
    """Redemption-code records with their original source provenance.

    Attributes:
        codes: Visible source code records in published order. The public
            client's ``redeem_codes()`` filters these for activity at every
            read, including cache hits; direct parsing can retain expired rows.
        total_count: Computed number of code records remaining in ``codes``.
    """

    codes: list[RedeemCode]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the number of codes in this result."""
        return len(self.codes)
