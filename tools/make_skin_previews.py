"""Extract the cover previews from the bundled skin archives.

The skins are the source; the page only shows what each pack already carries.
Every .tasp and .askin2 is a zip with a manifest.json whose Previews list (and
optional Cover field) names the screenshots inside the archive. This script
takes the cover (or the first preview when there is no Cover), crops it to
16:9 and writes 800x450 JPEG + WebP for the /skins/ gallery.

    git clone --depth 1 https://github.com/Audiosurf-Tweaker/BundledSkins.git \\
        content-source/bundled-skins
    python tools/make_skin_previews.py

The clone is git-ignored. Nothing is fetched in the browser: the gallery is
served as ordinary static images.
"""

from __future__ import annotations

import argparse
import io
import json
import pathlib
import re
import zipfile

from PIL import Image, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_SKINS = ROOT / "content-source" / "bundled-skins"
OUT = ROOT / "assets" / "img" / "skins"
COVER_SIZE = (800, 450)


def slugify(name: str) -> str:
    value = name.strip().lower().replace("'", "").replace("\u2019", "")
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    if not value:
        raise SystemExit(f"cannot make a slug from {name!r}")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skins-dir", type=pathlib.Path, default=DEFAULT_SKINS)
    parser.add_argument("--out-dir", type=pathlib.Path, default=OUT)
    args = parser.parse_args()

    archives = sorted(
        path
        for path in args.skins_dir.iterdir()
        if path.suffix.lower() in {".askin2", ".tasp"}
    )
    if not archives:
        raise SystemExit(f"no .askin2/.tasp archives in {args.skins_dir}")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for archive in archives:
        with zipfile.ZipFile(archive) as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8-sig"))
            previews = manifest.get("Previews") or []
            cover = manifest.get("Cover") or (previews[0] if previews else None)
            if not cover:
                raise SystemExit(f"{archive.name}: manifest has no Cover or Previews")
            candidates = [f"textures/{cover}", cover]
            member = next((name for name in candidates if name in zf.namelist()), None)
            if member is None:
                raise SystemExit(f"{archive.name}: cannot find preview {cover!r}")
            image = Image.open(io.BytesIO(zf.read(member))).convert("RGB")

        name = (manifest.get("Name") or archive.stem).strip()
        safe = ImageOps.fit(image, COVER_SIZE, method=Image.Resampling.LANCZOS)
        slug = slugify(name)
        safe.save(args.out_dir / f"{slug}.jpg", quality=82, optimize=True, progressive=True)
        safe.save(args.out_dir / f"{slug}.webp", quality=80, method=6)
        print(
            f"{slug:<20} {archive.suffix[1:]:<7} {len(previews)} previews  "
            f"cover={cover} ({image.width}x{image.height})"
        )

    print(f"{len(archives)} skin covers -> {args.out_dir.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
