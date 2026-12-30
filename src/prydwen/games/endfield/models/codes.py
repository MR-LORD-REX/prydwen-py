"""Visible redeem codes and rewards with read-time expiry evaluation."""

from datetime import date, datetime

from pydantic import AwareDatetime, computed_field

from prydwen.core.models import AssetLink, Dataset, Model


class RewardItem(Model):
    """One published redeem-code reward and its observed image.

    Attributes:
        name: Displayed currency or item name.
        quantity: Published item count, or None when the source omits it.
        source_id: Source reward ID, or None when unavailable; no official ID is
            inferred from the reward name.
        icon: Observed reward image, or None when absent.
    """

    name: str
    quantity: int | None
    source_id: str | None = None
    icon: AssetLink | None = None


class RedeemCode(Model):
    """A source-listed code whose redeemability is not guaranteed.

    Attributes:
        code: Exact redemption string.
        source_id: Source code-record ID, or None when unavailable.
        added_on: Source date added, or None when unavailable.
        expires_at: Known timezone-aware expiry instant, or None when no expiry
            is supplied; None does not imply permanent validity.
        expiry_timezone: Source timezone label retained separately from the
            parsed expiry, or None when absent.
        manually_expired: Whether the source explicitly marks the code expired.
        source_state: State such as ``active`` or ``expired`` from the source
            listing, before time-based filtering at read time.
        group: Source code-group/program identifier, or None when absent.
        rewards: Structured rewards in source order.
        legacy_rewards_text: Original legacy reward description, or None when
            the source does not provide that representation.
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

    def is_active(self, at: datetime) -> bool:
        """Apply manual expiry, known timestamps, and the source-listed state."""
        if at.tzinfo is None or at.utcoffset() is None:
            raise ValueError("at must be timezone-aware")
        if self.manually_expired or self.source_state == "expired":
            return False
        if self.expires_at is not None and at >= self.expires_at:
            return False
        return self.source_state == "active"


class RedeemCodes(Dataset):
    """Code result with the original Dataset provenance.

    Attributes:
        codes: Visible published codes remaining after the client's activity
            filter; known expiry is evaluated at read time even for cached data.
        total_count: Number of code records in this result.
    """

    codes: list[RedeemCode]

    @computed_field
    @property
    def total_count(self) -> int:
        """Return the number of codes in this result."""
        return len(self.codes)
