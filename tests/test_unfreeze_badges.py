from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from unfreeze_badges import compute_badge_rewrite, parse_pin_tag, unfreeze_badges  # noqa: E402

PKG_URL = "https://pypi.org/project/newrelic-sb-nrql-grammar/"
CODACY_DASH = "https://app.codacy.com/gl/softbutterfly/newrelic-sb-nrql-grammar/dashboard"
GITLAB_BASE = "https://gitlab.com/softbutterfly/open-source/newrelic-sb-nrql-grammar"
BADGE_SVGS = ("pyv.svg", "ver.svg", "dm.svg", "lic.svg", "grade.svg", "cov.svg", "pipe.svg")


def _badge_node(link_url: str, img_url: str, source_url: str) -> dict[str, Any]:
    return {
        "type": "link",
        "url": link_url,
        "urlSource": link_url,
        "children": [{"type": "image", "url": img_url, "urlSource": source_url}],
    }


def _build_sample_mdast(branch: str) -> dict[str, Any]:
    codacy_suffix = f"?branch={branch}" if branch == "develop" else ""
    entries = [
        ("https://dynova.io", "/_public/banner.png", "https://gitlab.com/org/assets/banner.png"),
        (PKG_URL, "/_public/pyv.svg", "https://img.shields.io/pypi/pyversions/newrelic-sb-nrql-grammar"),
        (PKG_URL, "/_public/ver.svg", "https://img.shields.io/pypi/v/newrelic-sb-nrql-grammar"),
        (PKG_URL, "/_public/dm.svg", "https://img.shields.io/pypi/dm/newrelic-sb-nrql-grammar"),
        (PKG_URL, "/_public/lic.svg", "https://img.shields.io/pypi/l/newrelic-sb-nrql-grammar"),
        (CODACY_DASH, "/_public/grade.svg", f"https://app.codacy.com/project/badge/Grade/abc123{codacy_suffix}"),
        (CODACY_DASH, "/_public/cov.svg", f"https://app.codacy.com/project/badge/Coverage/abc123{codacy_suffix}"),
        (f"{GITLAB_BASE}/-/commits/{branch}", "/_public/pipe.svg", f"{GITLAB_BASE}/badges/{branch}/pipeline.svg"),
    ]
    return {"mdast": {"type": "root", "children": [_badge_node(*entry) for entry in entries]}}


def _build_sample_html(with_prefix: str, branch: str) -> str:
    codacy_suffix = f"?branch={branch}" if branch == "develop" else ""
    links = [
        ("https://dynova.io", "banner.png", "https://gitlab.com/org/assets/banner.png"),
        (PKG_URL, "pyv.svg", "https://img.shields.io/pypi/pyversions/newrelic-sb-nrql-grammar"),
        (PKG_URL, "ver.svg", "https://img.shields.io/pypi/v/newrelic-sb-nrql-grammar"),
        (PKG_URL, "dm.svg", "https://img.shields.io/pypi/dm/newrelic-sb-nrql-grammar"),
        (PKG_URL, "lic.svg", "https://img.shields.io/pypi/l/newrelic-sb-nrql-grammar"),
        (CODACY_DASH, "grade.svg", f"https://app.codacy.com/project/badge/Grade/abc123{codacy_suffix}"),
        (CODACY_DASH, "cov.svg", f"https://app.codacy.com/project/badge/Coverage/abc123{codacy_suffix}"),
        (f"{GITLAB_BASE}/-/commits/{branch}", "pipe.svg", f"{GITLAB_BASE}/badges/{branch}/pipeline.svg"),
    ]
    anchors = "\n".join(
        f'<a href="{href}"><img src="{with_prefix}/_public/{img}" data-canonical-url="{src}"/></a>'
        for href, img, src in links
    )
    return (
        f'<html><head><link rel="preload" as="image" href="{with_prefix}/_public/ver.svg"/></head><body>\n'
        '<a href="https://example.com/docs">Docs</a>\n'
        f"{anchors}\n"
        f'<script>window.__remixContext = {{"img": "{with_prefix}/_public/ver.svg", '
        '"src": "https://img.shields.io/pypi/v/newrelic-sb-nrql-grammar", '
        f'"pipe": "{GITLAB_BASE}/-/commits/{branch}"}};</script>\n'
        "</body></html>"
    )


def _make_site(tmp_path: Path, *, with_prefix: str = "", branch: str = "develop") -> Path:
    public_dir = tmp_path / "_public"
    public_dir.mkdir(parents=True)
    (public_dir / "banner.png").write_bytes(b"png")
    for svg_name in BADGE_SVGS:
        (public_dir / svg_name).write_text("<svg/>", encoding="utf-8")
    (tmp_path / "index.json").write_text(json.dumps(_build_sample_mdast(branch)), encoding="utf-8")
    (tmp_path / "index.html").write_text(_build_sample_html(with_prefix, branch), encoding="utf-8")
    return tmp_path


def test_parse_pin_tag_validation() -> None:
    assert parse_pin_tag(None) is None
    info = parse_pin_tag("v0.1.0")
    assert info is not None and info.pypi_ver == "0.1.0" and info.tag_ref == "v0.1.0"
    with pytest.raises(ValueError, match="Invalid --pin-tag"):
        parse_pin_tag("not-a-tag")


def test_unfreeze_develop_mode_preserves_banner(tmp_path: Path) -> None:
    site = _make_site(tmp_path, branch="develop")
    assert unfreeze_badges(site) == (1, 1, 7)
    assert (site / "_public" / "banner.png").is_file()
    for svg_name in BADGE_SVGS:
        assert not (site / "_public" / svg_name).exists()

    html = (site / "index.html").read_text(encoding="utf-8")
    assert "/_public/banner.png" in html
    assert "ver.svg" not in html
    assert "https://img.shields.io/pypi/v/newrelic-sb-nrql-grammar" in html
    assert "https://app.codacy.com/project/badge/Grade/abc123?branch=develop" in html
    assert f"{GITLAB_BASE}/badges/develop/pipeline.svg" in html


def test_unfreeze_pin_tag_heals_legacy_artifact(tmp_path: Path) -> None:
    site = _make_site(tmp_path, with_prefix="/open-source/newrelic-sb-nrql-grammar/v0.1.0", branch="master")
    assert unfreeze_badges(site, pin_tag="v0.1.0") == (1, 1, 7)
    assert (site / "_public" / "banner.png").is_file()

    children = json.loads((site / "index.json").read_text(encoding="utf-8"))["mdast"]["children"]
    assert children[0]["children"][0]["url"] == "/_public/banner.png"
    assert children[1]["url"] == f"{PKG_URL}0.1.0/"
    assert children[1]["children"][0]["url"] == "https://img.shields.io/pypi/pyversions/newrelic-sb-nrql-grammar/0.1.0"
    assert children[2]["children"][0]["url"] == "https://img.shields.io/pypi/v/newrelic-sb-nrql-grammar/0.1.0"
    assert children[3]["url"] == PKG_URL
    assert children[3]["children"][0]["url"] == "https://img.shields.io/pypi/dm/newrelic-sb-nrql-grammar"
    assert children[4]["children"][0]["url"] == "https://img.shields.io/pypi/l/newrelic-sb-nrql-grammar/0.1.0"
    assert children[5]["children"][0]["url"] == "https://app.codacy.com/project/badge/Grade/abc123"
    assert children[6]["children"][0]["url"] == "https://app.codacy.com/project/badge/Coverage/abc123"
    assert children[7]["url"] == f"{GITLAB_BASE}/-/commits/v0.1.0"
    assert children[7]["children"][0]["url"] == f"{GITLAB_BASE}/badges/v0.1.0/pipeline.svg"

    html = (site / "index.html").read_text(encoding="utf-8")
    assert '<a href="https://example.com/docs">Docs</a>' in html
    assert "/open-source/newrelic-sb-nrql-grammar/v0.1.0/_public/banner.png" in html
    assert "/_public/ver.svg" not in html
    assert f'href="{PKG_URL}0.1.0/"' in html
    assert 'src="https://img.shields.io/pypi/v/newrelic-sb-nrql-grammar/0.1.0"' in html
    assert f'href="{GITLAB_BASE}/-/commits/v0.1.0"' in html
    assert f'"pipe": "{GITLAB_BASE}/-/commits/v0.1.0"' in html


def test_compute_badge_rewrite_ignores_non_badge() -> None:
    assert compute_badge_rewrite("https://example.com/logo.png", parse_pin_tag("v0.1.0")) is None
