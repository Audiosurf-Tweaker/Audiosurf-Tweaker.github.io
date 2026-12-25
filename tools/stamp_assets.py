"""Refresh ?v=<sha256 prefix> on every local stylesheet and script URL.

Run from the repo root after editing CSS or JS:

    python tools/stamp_assets.py

GitHub Pages serves every file with Cache-Control: max-age=600. The query
string is the first 12 hex characters of the file's SHA-256, so a fresh page
never pairs with an older stylesheet or script from the browser cache.
tools/audit.py fails when the value is missing or stale; this script is the
convenience that rewrites it in every HTML page.
"""

from __future__ import annotations

import hashlib
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = [ROOT / "index.html", *sorted(ROOT.glob("*/index.html"))]
PATTERN = re.compile(
    r"(?P<url>(?:\.\./)*assets/(?:css|js)/[A-Za-z0-9_.-]+\.(?:css|js))(?:\?v=[0-9a-f]+)?"
)


def main() -> None:
    changed = 0
    for page in PAGES:
        text = page.read_text(encoding="utf-8")

        def replace(match: re.Match[str]) -> str:
            url = match.group("url")
            target = (page.parent / url).resolve()
            if not target.is_file():
                return match.group(0)
            digest = hashlib.sha256(target.read_bytes()).hexdigest()[:12]
            return f"{url}?v={digest}"

        updated = PATTERN.sub(replace, text)
        if updated != text:
            page.write_text(updated, encoding="utf-8", newline="\n")
            changed += 1
            print("stamped", page.relative_to(ROOT))

    print(f"{len(PAGES)} pages checked, {changed} changed")


if __name__ == "__main__":
    main()
