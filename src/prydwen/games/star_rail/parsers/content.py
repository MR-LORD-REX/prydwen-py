"""Convert source sections to a deterministic, inert content tree."""

from __future__ import annotations

from bs4 import Comment, NavigableString, Tag
from pydantic import HttpUrl

from prydwen.parsing.assets import absolute_url, image
from prydwen.parsing.document import Document, attr, text

from ..models.sections import ContentKind, ContentNode, PageSection

_KINDS: dict[str, ContentKind] = {
    "p": "paragraph",
    "ul": "list",
    "ol": "list",
    "li": "list_item",
    "table": "table",
    "tr": "row",
    "td": "cell",
    "th": "cell",
    "a": "link",
    "strong": "strong",
    "b": "strong",
    "em": "emphasis",
    "i": "emphasis",
    "details": "details",
    "summary": "summary",
    "br": "break",
    "code": "code",
    "pre": "code",
    "blockquote": "quote",
    "input": "control",
    "select": "control",
}


def content(node: Tag | None, document: Document) -> list[ContentNode]:
    """Retain nesting, inline links, emphasis, lists, images, and table spans in source order."""
    if node is None:
        return []

    def visit(child: Tag | NavigableString) -> list[ContentNode]:
        if isinstance(child, Comment):
            return []
        if isinstance(child, NavigableString):
            value = " ".join(str(child).split())
            return [ContentNode(kind="text", text=value)] if value else []
        if child.name in {"script", "style", "svg", "noscript"} or attr(child, "aria-hidden") == "true":
            return []
        if child.name == "img":
            link = image(child, document.url)
            return [ContentNode(kind="image", image=link)] if link else []
        children = [
            result
            for nested in child.children
            if isinstance(nested, (Tag, NavigableString))
            for result in visit(nested)
        ]
        identifier = attr(child, "id")
        label = attr(child, "aria-label") or attr(child, "title")
        role = attr(child, "role")
        if child.name in {"iframe", "video"} or "yt-facade" in child.get("class", []):
            url = absolute_url(attr(child, "src") or attr(child, "data-src"), document.url)
            return [
                ContentNode(
                    kind="video",
                    label=label,
                    url=HttpUrl(url) if url else None,
                    children=children,
                    video_id=attr(child, "data-video-id"),
                )
            ]
        if child.name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            return [
                ContentNode(kind="heading", level=int(child.name[1]), children=children, source_id=identifier)
            ]
        kind = _KINDS.get(child.name, "group")
        if kind == "group" and not (identifier or label or role):
            return children
        url = absolute_url(attr(child, "href"), document.url) if child.name == "a" else None
        spans = {}
        for key in ("colspan", "rowspan"):
            span = attr(child, key)
            if span and span.isdecimal():
                spans[key] = int(span)
        return [
            ContentNode(
                kind=kind,
                children=children,
                source_id=identifier,
                label=label,
                role=role,
                url=HttpUrl(url) if url else None,
                ordered=child.name == "ol" if kind == "list" else None,
                text=attr(child, "value") if kind == "control" else None,
                colspan=spans.get("colspan"),
                rowspan=spans.get("rowspan"),
            )
        ]

    return [
        result
        for child in node.children
        if isinstance(child, (Tag, NavigableString))
        for result in visit(child)
    ]


def page_sections(document: Document) -> list[PageSection]:
    """Discover all published character tabs instead of hard-coding five assumed sections."""
    labels = {
        (attr(anchor, "href") or "").removeprefix("#"): text(anchor)
        for anchor in document.soup.select('.anchor-row a[href^="#"]')
    }
    return [
        PageSection(
            key=str(node["id"]),
            title=labels.get(str(node["id"]), str(node["id"])),
            content=content(node, document),
        )
        for node in document.soup.select(".section-group[id]")
    ]
