"""MkDocs hooks for Requipso documentation.

In CI (when ``MKDOCS_ABSOLUTE_LINKS=1``), rewrites every ``href`` attribute in
the built HTML files to an absolute URL and fails the build if any non-absolute
``href`` remains. Local builds and ``mkdocs serve`` are left untouched.
"""

from __future__ import annotations

import logging
import os
import re
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.exceptions import BuildError

log = logging.getLogger("mkdocs.hooks.absolute_links")

TARGET_TAGS = frozenset({"a", "area", "link"})
NON_HTTP_SCHEMES = frozenset({"mailto", "tel", "javascript", "data"})

_TAG_PREFIX_RE = re.compile(r"^<\s*[^\s/>]+")
_ATTR_RE = re.compile(
    r"""
    (?P<prefix>\s*)
    (?P<name>[^\s=/>"']+)
    (?:
        (?P<eq>\s*=\s*)
        (?:
            "(?P<dq>[^"]*)"
            | '(?P<sq>[^']*)'
            | (?P<uq>[^\s"'=<>`]+)
        )
    )?
    """,
    re.VERBOSE,
)


def _line_start_offsets(text: str) -> list[int]:
    offsets = [0]
    idx = text.find("\n")
    while idx != -1:
        offsets.append(idx + 1)
        idx = text.find("\n", idx + 1)
    return offsets


def _page_url(version_root: str, site_dir: Path, html_file: Path) -> str:
    rel = html_file.relative_to(site_dir).as_posix()
    if rel == "index.html":
        return version_root
    if rel.endswith("/index.html"):
        return urljoin(version_root, rel.removesuffix("index.html"))
    return urljoin(version_root, rel)


def _is_absolute_href(href: str) -> bool:
    parts = urlsplit(href.strip())
    scheme = parts.scheme.lower()
    if scheme in {"http", "https"}:
        return bool(parts.netloc)
    return scheme in NON_HTTP_SCHEMES


def _absolutize_href(href: str, page_url: str) -> str:
    stripped = href.strip()
    parts = urlsplit(stripped)
    if parts.scheme:
        return stripped
    if parts.netloc:
        page_scheme = urlsplit(page_url).scheme or "https"
        return f"{page_scheme}:{stripped}"
    return urljoin(page_url, stripped)


def _rewrite_tag_hrefs(raw_tag: str, page_url: str) -> str:
    prefix_match = _TAG_PREFIX_RE.match(raw_tag)
    if prefix_match is None:
        return raw_tag

    pos = prefix_match.end()
    last_copied = 0
    chunks: list[str] = []

    while True:
        match = _ATTR_RE.match(raw_tag, pos)
        if match is None:
            break
        pos = match.end()

        if match.group("name").lower() != "href" or match.group("eq") is None:
            continue

        raw_val = (
            match.group("dq")
            if match.group("dq") is not None
            else match.group("sq")
            if match.group("sq") is not None
            else match.group("uq")
        )
        if raw_val is None:
            continue

        decoded = unescape(raw_val)
        rewritten = _absolutize_href(decoded, page_url)
        if rewritten == decoded:
            continue

        val_start = match.end("eq")
        val_end = match.end()
        chunks.append(raw_tag[last_copied:val_start])
        chunks.append(f'"{escape(rewritten, quote=True)}"')
        last_copied = val_end

    if not chunks:
        return raw_tag
    chunks.append(raw_tag[last_copied:])
    return "".join(chunks)


def rewrite_html_hrefs(html: str, page_url: str) -> str:
    """Rewrite all ``href`` attributes on target tags in ``html`` to absolute URLs."""
    line_starts = _line_start_offsets(html)
    replacements: list[tuple[int, int, str]] = []

    class _Rewriter(HTMLParser):
        def handle_starttag(
            self, tag: str, attrs: list[tuple[str, str | None]]
        ) -> None:
            if tag.lower() not in TARGET_TAGS:
                return
            if not any(
                name.lower() == "href" and val is not None for name, val in attrs
            ):
                return
            raw_tag = self.get_starttag_text()
            if raw_tag is None:
                return
            rewritten_tag = _rewrite_tag_hrefs(raw_tag, page_url)
            if rewritten_tag == raw_tag:
                return

            line, col = self.getpos()
            start = line_starts[line - 1] + col
            end = start + len(raw_tag)
            if html[start:end] != raw_tag:
                raise BuildError(
                    f"HTML offset mismatch while rewriting {raw_tag!r} at {line}:{col}"
                )
            replacements.append((start, end, rewritten_tag))

    parser = _Rewriter(convert_charrefs=True)
    parser.feed(html)
    parser.close()

    if not replacements:
        return html

    out: list[str] = []
    cursor = 0
    for start, end, rewritten_tag in replacements:
        out.append(html[cursor:start])
        out.append(rewritten_tag)
        cursor = end
    out.append(html[cursor:])
    return "".join(out)


def find_non_absolute_hrefs(html: str, label: str) -> list[str]:
    """Return descriptions of any non-absolute ``href`` attributes in ``html``."""
    violations: list[str] = []

    class _Auditor(HTMLParser):
        def handle_starttag(
            self, tag: str, attrs: list[tuple[str, str | None]]
        ) -> None:
            if tag.lower() not in TARGET_TAGS:
                return
            for name, val in attrs:
                if name.lower() == "href" and val is not None:
                    if not _is_absolute_href(val):
                        line, col = self.getpos()
                        violations.append(f"{label}:{line}:{col} <{tag} href={val!r}>")

    parser = _Auditor(convert_charrefs=True)
    parser.feed(html)
    parser.close()
    return violations


def _resolve_version_root(config: MkDocsConfig) -> str:
    env_root = os.environ.get("DOCS_SITE_URL", "").strip()
    root = env_root or (config.site_url or "").strip()
    if not root:
        raise BuildError(
            "MKDOCS_ABSOLUTE_LINKS=1 requires DOCS_SITE_URL or site_url to be set."
        )

    parts = urlsplit(root)
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc:
        raise BuildError(f"Invalid site URL for absolute links: {root!r}")

    base = root.rstrip("/") + "/"
    version = os.environ.get("MIKE_DOCS_VERSION", "").strip().strip("/")
    if version and env_root:
        return urljoin(base, f"{version}/")
    return base


def on_config(config: MkDocsConfig) -> MkDocsConfig:
    """Ensure ``site_url`` is populated when testing ``MKDOCS_ABSOLUTE_LINKS=1`` locally."""
    if os.environ.get("MKDOCS_ABSOLUTE_LINKS") != "1":
        return config
    if not config.site_url:
        config.site_url = _resolve_version_root(config)
    return config


def on_post_build(config: MkDocsConfig) -> None:
    """Rewrite and verify all ``href`` links when ``MKDOCS_ABSOLUTE_LINKS=1``."""
    if os.environ.get("MKDOCS_ABSOLUTE_LINKS") != "1":
        return

    version_root = _resolve_version_root(config)
    site_dir = Path(config.site_dir)
    html_files = sorted(site_dir.rglob("*.html"))

    violations: list[str] = []
    rewritten_count = 0

    for html_file in html_files:
        original = html_file.read_text(encoding="utf-8")
        page_url = _page_url(version_root, site_dir, html_file)
        updated = rewrite_html_hrefs(original, page_url)
        if updated != original:
            html_file.write_text(updated, encoding="utf-8")
            rewritten_count += 1

        rel_label = html_file.relative_to(site_dir).as_posix()
        violations.extend(find_non_absolute_hrefs(updated, rel_label))

    if violations:
        preview = "\n".join(violations[:20])
        suffix = (
            f"\n... and {len(violations) - 20} more" if len(violations) > 20 else ""
        )
        raise BuildError(
            f"Found {len(violations)} non-absolute href(s) in built docs:\n"
            f"{preview}{suffix}"
        )

    log.info(
        "Rewrote hrefs to absolute URLs under %s (%d/%d HTML files updated, 0 relative links remaining).",
        version_root,
        rewritten_count,
        len(html_files),
    )
