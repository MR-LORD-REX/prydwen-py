"""Shared validated output types and source provenance."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, HttpUrl


class Model(BaseModel):
    """Base for validated outputs with frozen fields and forbidden extra keys.

    Freezing prevents field reassignment; nested lists and dictionaries are not
    made immutable. Subclasses document their own data under ``Attributes``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")


class Identifier(Model):
    """A display name and the identifier accepted by resource lookups.

    Attributes:
        name: Human-readable source name, which need not be unique.
        identifier: Source slug or other lookup key returned by a list method.
            Pass this value to the corresponding detail method rather than
            deriving an identifier from the display name.
    """

    name: str
    identifier: str


class AssetLink(Model):
    """An observed image reference; constructing it does not download an image.

    Attributes:
        url: Absolute HTTP or HTTPS image URL resolved from the source page or
            its embedded metadata.
        alt: Source alternative text, or ``None`` when unavailable.
        width: Positive width declared by the source, in pixels; ``None`` when
            absent or invalid. This is not measured from the image file.
        height: Positive height declared by the source, in pixels; ``None``
            when absent or invalid.
    """

    url: HttpUrl
    alt: str | None = None
    width: int | None = Field(default=None, gt=0)
    height: int | None = Field(default=None, gt=0)


class EntityAssets(Model):
    """Known image variants without speculative URL construction.

    Attributes:
        icon: Small catalog or entity icon, when observed.
        card: Card-format artwork, when observed.
        portrait: Character or entity portrait, when observed.
        background: Background artwork associated with the entity, when observed.
        additional: Other observed image references that have no dedicated slot.
            An empty list means no additional variants were recorded.
    """

    icon: AssetLink | None = None
    card: AssetLink | None = None
    portrait: AssetLink | None = None
    background: AssetLink | None = None
    additional: list[AssetLink] = Field(default_factory=list)


class Diagnostic(Model):
    """A recoverable source or cache issue attached to a dataset.

    Attributes:
        code: Machine-readable issue category, such as ``embedded_unavailable``
            or ``official_id_unresolved``.
        message: Human-readable explanation, including source context when known.
        record_key: Identifier of the affected record, or ``None`` for an issue
            that applies to the dataset or has no known record.
        field_path: Parser-provided location of the affected field, such as
            ``schedules.asia``; ``None`` when no location is supplied.
    """

    code: str
    message: str
    record_key: str | None = None
    field_path: str | None = None


class SourceInfo(Model):
    """Provenance of the upstream document that established a dataset.

    Attributes:
        url: URL recorded for the fetched HTML page or JSON endpoint.
        fetched_at: Timezone-aware instant when the document was fetched. Reading
            cached data preserves this original timestamp.
        updated_on: Publication update date parsed from the source page, or
            ``None`` when absent or unparseable; not the local cache date.
        content_sha256: Hexadecimal SHA-256 digest of the source text encoded as
            UTF-8, used to identify the document content.
        parser_version: Integer parser revision recorded for cache validation;
            independent of the package version and game patch.
        extraction: ``dom`` for HTML extraction, ``dom+embedded`` when embedded
            metadata was used, or ``json`` for a JSON response.
    """

    url: HttpUrl
    fetched_at: AwareDatetime
    updated_on: date | None = None
    content_sha256: str
    parser_version: int = 1
    extraction: Literal["dom", "dom+embedded", "json"] = "dom"


class DeliveryInfo(Model):
    """How the current call obtained its data.

    Attributes:
        from_cache: Whether the loader served a validated cached resource rather
            than fetching that resource for this call.
        read_at: Timezone-aware instant when the loader returned the resource.
            This changes between reads, unlike ``SourceInfo.fetched_at``.
    """

    from_cache: bool
    read_at: AwareDatetime


class Dataset(Model):
    """Source and delivery metadata inherited by resource results.

    Attributes:
        source: Provenance of the primary document used to parse this resource.
        diagnostics: Recoverable extraction or cache issues. An empty list means
            none were recorded, rather than certifying source completeness.
        delivery: Information about the current loader read, or ``None`` before
            delivery is attached. Excluded from model serialization and caches
            so a later read cannot inherit an earlier call's delivery state.
    """

    source: SourceInfo
    diagnostics: list[Diagnostic] = Field(default_factory=list)
    delivery: DeliveryInfo | None = Field(default=None, exclude=True)
