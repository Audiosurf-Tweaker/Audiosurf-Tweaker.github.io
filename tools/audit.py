"""Static audit of the site: broken local links, missing assets, stray ids.

Run from the repo root:  python tools/audit.py

Scans index.html and every ``*/index.html`` page (the /scripts/, /skyboxes/ and
/skins/ overviews).

Checks
  * every local `src` / `href` points at a file that exists
  * every `#anchor`, on the same page or another local page, points at an id that exists
  * every `url(...)` in the CSS points at a file that exists
  * every local stylesheet/script URL has a ?v=<sha256 prefix> that matches the file
  * every `<img>` that is not decorative has an `alt` attribute
  * duplicate ids on a page

Exit code 1 if anything is wrong, so it can be wired into CI later.
"""

from __future__ import annotations

import hashlib
import pathlib
import re
import sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = [ROOT / "index.html", *sorted(ROOT.glob("*/index.html"))]
CSS = sorted((ROOT / "assets" / "css").glob("*.css"))
EXTERNAL = ("http://", "https://", "mailto:", "//", "data:")

problems: list[str] = []


class Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.refs: list[tuple[str, str, int]] = []  # (attr, value, line)
        self.anchors: list[tuple[str, int]] = []
        self.images: list[tuple[bool, int]] = []  # (has_alt, line)
        self.assets: list[tuple[str, str, int]] = []  # (kind, href/src, line)
        self._in_svg_symbol = 0

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        line = self.getpos()[0]

        if tag == "symbol":
            self._in_svg_symbol += 1
        if tag == "use":
            # <use href="#i-x"> is sprite plumbing, not a page anchor
            return

        if "id" in attributes:
            self.ids.append(attributes["id"])

        for attr in ("src", "href"):
            value = attributes.get(attr)
            if not value:
                continue
            if value.startswith("#"):
                self.anchors.append((value[1:], line))
            elif not value.startswith(EXTERNAL):
                self.refs.append((attr, value, line))

        if tag == "link":
            rel = (attributes.get("rel") or "").split()
            value = attributes.get("href")
            if value and (
                "stylesheet" in rel
                or ("preload" in rel and attributes.get("as") == "style")
            ):
                self.assets.append(("style", value, line))
        elif tag == "script":
            value = attributes.get("src")
            if value:
                self.assets.append(("script", value, line))

        if tag == "img":
            self.images.append(("alt" in attributes, line))

    def handle_endtag(self, tag):
        if tag == "symbol" and self._in_svg_symbol:
            self._in_svg_symbol -= 1


def page_path(target: pathlib.Path) -> pathlib.Path:
    """Resolve a linked directory to its index.html so its anchors can be checked."""
    if target.is_dir():
        index = target / "index.html"
        if index.is_file():
            return index.resolve()
    return target.resolve()


def main() -> int:
    parsed: dict[pathlib.Path, Collector] = {}
    for page in PAGES:
        if not page.is_file():
            problems.append(f"missing page {page.relative_to(ROOT)}")
            continue
        collector = Collector()
        collector.feed(page.read_text(encoding="utf-8"))
        parsed[page.resolve()] = collector

    ids_by_page = {path: set(collector.ids) for path, collector in parsed.items()}
    total_refs = total_anchors = total_images = total_ids = total_assets = 0

    for page, collector in parsed.items():
        label = page.relative_to(ROOT).as_posix()
        total_refs += len(collector.refs)
        total_anchors += len(collector.anchors)
        total_images += len(collector.images)
        total_ids += len(collector.ids)
        total_assets += len(collector.assets)

        duplicates = {i for i in collector.ids if collector.ids.count(i) > 1}
        for dup in sorted(duplicates):
            problems.append(f"{label}: duplicate id #{dup}")

        for anchor, line in collector.anchors:
            if anchor and anchor not in ids_by_page[page]:
                problems.append(f"{label}:{line}: #{anchor} has no matching id")

        for attr, value, line in collector.refs:
            path_part, _, fragment = value.partition("#")
            path_part = path_part.split("?")[0]
            target = page_path((page.parent / path_part).resolve() if path_part else page)
            if not target.exists():
                problems.append(f'{label}:{line}: {attr}="{value}" does not exist')
                continue
            if fragment and target in ids_by_page and fragment not in ids_by_page[target]:
                problems.append(
                    f"{label}:{line}: {value} points at #{fragment}, which has no matching id"
                )

        for has_alt, line in collector.images:
            if not has_alt:
                problems.append(f"{label}:{line}: <img> without alt")

        # GitHub Pages puts max-age=600 on everything. A query-string version by content hash
        # keeps a fresh HTML file from pairing with a stylesheet or script from an older deploy.
        for kind, value, line in collector.assets:
            if value.startswith(EXTERNAL):
                continue
            path_part, _, query = value.partition("?")
            target = (page.parent / path_part).resolve()
            if not target.exists():
                continue  # already reported by the local-ref pass above
            digest = hashlib.sha256(target.read_bytes()).hexdigest()[:12]
            expected = f"v={digest}"
            if query != expected:
                problems.append(
                    f"{label}:{line}: {kind} {path_part} needs ?{expected} "
                    f"(the file changed or the version is missing)"
                )

    for stylesheet in CSS:
        if not stylesheet.exists():
            problems.append(f"missing stylesheet {stylesheet.relative_to(ROOT)}")
            continue
        text = stylesheet.read_text(encoding="utf-8")
        # Inline SVG data URIs contain their own url(#filter) references; drop the
        # whole quoted data URI before looking for files on disk. The URI's own
        # inner quotes are single quotes inside a double-quoted url(), so match each
        # delimiter separately.
        text = re.sub(r'url\(\s*"data:[^"]*"\s*\)', "", text)
        text = re.sub(r"url\(\s*'data:[^']*'\s*\)", "", text)
        for match in re.finditer(r"url\((['\"]?)([^'\")]+)\1\)", text):
            value = match.group(2).strip()
            if value.startswith(("data:", "http://", "https://", "#")):
                continue
            target = (stylesheet.parent / value).resolve()
            if not target.exists():
                problems.append(
                    f"{stylesheet.relative_to(ROOT)}: url({value}) does not exist"
                )

    if problems:
        print(f"{len(problems)} problem(s):")
        for problem in problems:
            print("  -", problem)
        return 1

    print(
        f"ok: {len(parsed)} pages, {total_refs} local refs, {total_anchors} anchors, "
        f"{total_images} images, {total_ids} ids, {total_assets} cache-busted assets, "
        f"{len(CSS)} stylesheets"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
