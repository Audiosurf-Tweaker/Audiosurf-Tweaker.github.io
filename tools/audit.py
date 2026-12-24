"""Static audit of the landing page: broken local links, missing assets, stray ids.

Run from the repo root:  python tools/audit.py

Checks
  * every local `src` / `href` in index.html points at a file that exists
  * every in-page `#anchor` points at an id that exists
  * every `url(...)` in the CSS points at a file that exists
  * every local stylesheet/script URL has a ?v=<sha256 prefix> that matches the file
  * every `<img>` that is not decorative has an `alt` attribute
  * duplicate ids

Exit code 1 if anything is wrong, so it can be wired into CI later.
"""

from __future__ import annotations

import hashlib
import pathlib
import re
import sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
CSS = [ROOT / "assets" / "css" / "site.css", ROOT / "assets" / "css" / "fonts.css"]

problems: list[str] = []


class Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.refs: list[tuple[str, str, int]] = []  # (kind, value, line)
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
            elif not value.startswith(("http://", "https://", "mailto:", "//", "data:")):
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


def main() -> int:
    html = INDEX.read_text(encoding="utf-8")
    parser = Collector()
    parser.feed(html)

    duplicates = {i for i in parser.ids if parser.ids.count(i) > 1}
    for dup in sorted(duplicates):
        problems.append(f"duplicate id #{dup}")

    known = set(parser.ids)
    for anchor, line in parser.anchors:
        if anchor and anchor not in known:
            problems.append(f"index.html:{line}: #{anchor} has no matching id")

    for attr, value, line in parser.refs:
        target = (ROOT / value.split("?")[0].split("#")[0]).resolve()
        if not target.exists():
            problems.append(f"index.html:{line}: {attr}=\"{value}\" does not exist")

    for has_alt, line in parser.images:
        if not has_alt:
            problems.append(f"index.html:{line}: <img> without alt")

    # GitHub Pages puts max-age=600 on everything. A query-string version by content hash
    # keeps a fresh HTML file from pairing with a stylesheet or script from an older deploy.
    for kind, value, line in parser.assets:
        if value.startswith(("http://", "https://", "//", "data:")):
            continue
        path_part, _, query = value.partition("?")
        target = (ROOT / path_part).resolve()
        if not target.exists():
            continue  # already reported by the local-ref pass above
        digest = hashlib.sha256(target.read_bytes()).hexdigest()[:12]
        expected = f"v={digest}"
        if query != expected:
            problems.append(
                f"index.html:{line}: {kind} {path_part} needs ?{expected} "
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
        f"ok: {len(parser.refs)} local refs, {len(parser.anchors)} anchors, "
        f"{len(parser.images)} images, {len(parser.ids)} ids, "
        f"{len(parser.assets)} cache-busted assets"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
