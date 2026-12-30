#!/usr/bin/env python3
"""Unfreeze dynamic CI, PyPI, and Codacy badges in built MyST HTML/JSON output.

Rewrites frozen `/_public/<hash>.svg` badge references back to their live
canonical URLs (optionally pinned to a release tag with ``--pin-tag vX.Y.Z``)
across JSON metadata, SSR HTML, and serialized React Router / Remix hydration
payloads, then deletes orphaned badge SVG files from ``_public/``.
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DOCS_TAG_RE = re.compile(r"^v?(\d+\.\d+\.\d+)$")
PYPI_VER_RE = re.compile(r"^https://img\.shields\.io/pypi/(pyversions|v|l)/([^/?#]+?)(?:/[^/?#]+)?$")
PYPI_DM_RE = re.compile(r"^https://img\.shields\.io/pypi/dm/([^/?#]+)$")
CODACY_RE = re.compile(r"^https://app\.codacy\.com/project/badge/(Grade|Coverage)/([A-Za-z0-9]+)(?:\?.*)?$")
GITLAB_RE = re.compile(r"^https://gitlab\.com/(.+)/badges/([^/]+)/pipeline\.svg$")
PUBLIC_SVG_RE = re.compile(r"/_public/([^/\"'\\<>]+\.svg)$")
IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
ANCHOR_IMG_RE = re.compile(
    r'(<a\b[^>]*\bhref=")([^"]+)("[^>]*>(?:(?!</a>).)*?<img\b[^>]*\bdata-canonical-url=")([^"]+)(")',
    re.IGNORECASE | re.DOTALL,
)
ATTR_SRC_RE = re.compile(r'(\bsrc=")([^"]+)(")', re.IGNORECASE)
ATTR_CANON_RE = re.compile(r'(\bdata-canonical-url=")([^"]+)(")', re.IGNORECASE)


@dataclass(frozen=True)
class TagInfo:
    """Normalized release tag metadata used when pinning badge URLs."""

    pypi_ver: str
    tag_ref: str


@dataclass(frozen=True)
class BadgeRewrite:
    """Computed live image URL and optional parent link URL for a badge."""

    image_url: str
    link_url: str | None


def parse_pin_tag(raw_tag: str | None) -> TagInfo | None:
    """Parse an optional release tag such as ``v0.1.0`` or ``0.1.0``."""
    if not raw_tag:
        return None
    match = DOCS_TAG_RE.match(raw_tag.strip())
    if not match:
        raise ValueError(f"Invalid --pin-tag value (expected vX.Y.Z or X.Y.Z): {raw_tag!r}")
    pypi_ver = match.group(1)
    return TagInfo(pypi_ver=pypi_ver, tag_ref=f"v{pypi_ver}")


def _rewrite_pypi(url: str, tag_info: TagInfo | None) -> BadgeRewrite | None:
    ver_match = PYPI_VER_RE.match(url)
    if ver_match:
        kind, pkg = ver_match.group(1), ver_match.group(2)
        if tag_info:
            return BadgeRewrite(
                image_url=f"https://img.shields.io/pypi/{kind}/{pkg}/{tag_info.pypi_ver}",
                link_url=f"https://pypi.org/project/{pkg}/{tag_info.pypi_ver}/",
            )
        return BadgeRewrite(image_url=url, link_url=None)
    dm_match = PYPI_DM_RE.match(url)
    if dm_match:
        return BadgeRewrite(image_url=f"https://img.shields.io/pypi/dm/{dm_match.group(1)}", link_url=None)
    return None


def compute_badge_rewrite(url: str, tag_info: TagInfo | None) -> BadgeRewrite | None:
    """Return the live/pinned rewrite for a dynamic badge URL, or ``None``."""
    pypi = _rewrite_pypi(url, tag_info)
    if pypi is not None:
        return pypi

    codacy_match = CODACY_RE.match(url)
    if codacy_match:
        if tag_info:
            base = f"https://app.codacy.com/project/badge/{codacy_match.group(1)}/{codacy_match.group(2)}"
            return BadgeRewrite(image_url=base, link_url=None)
        return BadgeRewrite(image_url=url, link_url=None)

    gitlab_match = GITLAB_RE.match(url)
    if gitlab_match:
        ns = gitlab_match.group(1)
        if tag_info:
            return BadgeRewrite(
                image_url=f"https://gitlab.com/{ns}/badges/{tag_info.tag_ref}/pipeline.svg",
                link_url=f"https://gitlab.com/{ns}/-/commits/{tag_info.tag_ref}",
            )
        return BadgeRewrite(image_url=url, link_url=None)
    return None


def _update_parent_link(parent: dict[str, Any] | None, new_link: str | None, link_map: dict[str, str]) -> bool:
    if not new_link or not parent or parent.get("type") != "link":
        return False
    old_link = str(parent.get("url") or "")
    if old_link == new_link:
        return False
    link_map[old_link] = new_link
    parent["url"] = new_link
    if "urlSource" in parent:
        parent["urlSource"] = new_link
    return True


def _process_image_node(
    node: dict[str, Any],
    parent: dict[str, Any] | None,
    tag_info: TagInfo | None,
    svg_map: dict[str, str],
    source_map: dict[str, str],
    link_map: dict[str, str],
) -> bool:
    url = str(node.get("url") or "")
    source = str(node.get("urlSource") or url)
    rewrite = compute_badge_rewrite(source, tag_info)
    if rewrite is None:
        return False

    changed = False
    svg_match = PUBLIC_SVG_RE.search(url)
    if svg_match:
        svg_map[svg_match.group(1)] = rewrite.image_url
    if url != rewrite.image_url:
        node["url"] = rewrite.image_url
        changed = True
    if "urlSource" in node and source != rewrite.image_url:
        source_map[source] = rewrite.image_url
        node["urlSource"] = rewrite.image_url
        changed = True
    return _update_parent_link(parent, rewrite.link_url, link_map) or changed


def _walk_json(
    node: Any,
    parent: dict[str, Any] | None,
    tag_info: TagInfo | None,
    svg_map: dict[str, str],
    source_map: dict[str, str],
    link_map: dict[str, str],
) -> bool:
    changed = False
    if isinstance(node, dict):
        if node.get("type") == "image":
            changed = _process_image_node(node, parent, tag_info, svg_map, source_map, link_map) or changed
        for value in node.values():
            changed = _walk_json(value, node, tag_info, svg_map, source_map, link_map) or changed
    elif isinstance(node, list):
        for item in node:
            changed = _walk_json(item, parent, tag_info, svg_map, source_map, link_map) or changed
    return changed


def _rewrite_html_img_tag(match: re.Match[str], tag_info: TagInfo | None) -> str:
    tag = match.group(0)
    canon_match = ATTR_CANON_RE.search(tag)
    if not canon_match:
        return tag
    raw_canon = html_lib.unescape(canon_match.group(2))
    rewrite = compute_badge_rewrite(raw_canon, tag_info)
    if rewrite is None:
        return tag
    escaped = html_lib.escape(rewrite.image_url, quote=True)
    updated = ATTR_SRC_RE.sub(lambda m: f"{m.group(1)}{escaped}{m.group(3)}", tag)
    return ATTR_CANON_RE.sub(lambda m: f"{m.group(1)}{escaped}{m.group(3)}", updated)


def _rewrite_html_anchor(match: re.Match[str], tag_info: TagInfo | None) -> str:
    prefix, href, mid, raw_canon, suffix = match.groups()
    rewrite = compute_badge_rewrite(html_lib.unescape(raw_canon), tag_info)
    if rewrite is None or not rewrite.link_url:
        return match.group(0)
    escaped_href = html_lib.escape(rewrite.link_url, quote=True)
    if href == escaped_href:
        return match.group(0)
    return f"{prefix}{escaped_href}{mid}{raw_canon}{suffix}"


def _rewrite_html_content(
    content: str,
    tag_info: TagInfo | None,
    svg_map: dict[str, str],
    source_map: dict[str, str],
    link_map: dict[str, str],
) -> str:
    updated = content
    for filename, live_url in svg_map.items():
        pattern = re.compile(r'(?:/[^"\'\\<>\s]*)?/_public/' + re.escape(filename))
        updated = pattern.sub(live_url, updated)
    for old_source, new_source in source_map.items():
        updated = updated.replace(old_source, new_source)
    if tag_info:
        for old_link, new_link in link_map.items():
            if "/-/commits/" in old_link:
                updated = updated.replace(old_link, new_link)
        updated = ANCHOR_IMG_RE.sub(lambda m: _rewrite_html_anchor(m, tag_info), updated)
    return IMG_TAG_RE.sub(lambda m: _rewrite_html_img_tag(m, tag_info), updated)


def _delete_frozen_svgs(html_dir: Path, svg_filenames: set[str]) -> int:
    removed = 0
    public_dir = html_dir / "_public"
    if not public_dir.is_dir():
        return 0
    for filename in sorted(svg_filenames):
        target = public_dir / filename
        if target.is_file():
            target.unlink()
            removed += 1
    return removed


def unfreeze_badges(html_dir: Path, pin_tag: str | None = None) -> tuple[int, int, int]:
    """Rewrite frozen badge SVGs to live URLs inside ``html_dir``.

    Returns:
        Tuple ``(json_files_updated, html_files_updated, svgs_removed)``.
    """
    tag_info = parse_pin_tag(pin_tag)
    svg_map: dict[str, str] = {}
    source_map: dict[str, str] = {}
    link_map: dict[str, str] = {}

    json_updated = 0
    for json_path in sorted(html_dir.rglob("*.json")):
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if _walk_json(data, None, tag_info, svg_map, source_map, link_map):
            json_path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            json_updated += 1

    html_updated = 0
    for html_path in sorted(html_dir.rglob("*.html")):
        original = html_path.read_text(encoding="utf-8")
        rewritten = _rewrite_html_content(original, tag_info, svg_map, source_map, link_map)
        if rewritten != original:
            html_path.write_text(rewritten, encoding="utf-8")
            html_updated += 1

    svgs_removed = _delete_frozen_svgs(html_dir, set(svg_map))
    return json_updated, html_updated, svgs_removed


def main() -> None:
    """CLI entry point for unfreezing dynamic MyST badges."""
    parser = argparse.ArgumentParser(description="Unfreeze dynamic badge SVGs in built MyST HTML output.")
    parser.add_argument("html_dir", type=Path, help="Built HTML directory (e.g. _build/html or public/v0.1.0).")
    parser.add_argument("--pin-tag", default=None, help="Optional release tag to pin badge URLs (e.g. v0.1.0).")
    args = parser.parse_args()

    json_count, html_count, svg_count = unfreeze_badges(args.html_dir, pin_tag=args.pin_tag)
    print(f"Unfroze badges in {args.html_dir}: {json_count} JSON, {html_count} HTML updated, {svg_count} SVGs removed.")


if __name__ == "__main__":
    main()
