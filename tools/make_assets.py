"""Generate the landing page's raster assets from the source screenshots.

Run from the repo root:  python tools/make_assets.py

Inputs
  main page screenshots/DiscoBall.jpg        the hero gameplay shot (2560x1440)
  main page screenshots/skybox-city.jpg      an in-game shader sky (2560x1440)
  main page screenshots/skybox-aurora.jpg    a second shader sky (2560x1440)
  main page screenshots/d3d-hero.png         Direct3D gameplay capture (2560x1440)
  main page screenshots/profiler-dark.png     the in-game profiler panel (1312x837)
  main page screenshots/d3d-approval.png     the Scripts tab capture (1398x692)
  main page screenshots/puzzlepro-hud.jpg    PuzzlePRO HUD in game (2560x1440)
  main page screenshots/nano-neon-discoball.jpg  Nano Neon in game (1920x1080)
  main page screenshots/canvas.jpg           Canvas in game (2560x1440)

Outputs (assets/img/)
  hero-2560.jpg / hero-1600.jpg / hero-960.jpg   srcset ladder for the hero
  og.jpg                                        1200x630 social preview card
  skybox-city.jpg / skybox-aurora.jpg            in-game captures, top half only
  d3d-chams-2432.* / d3d-chams-1200.*           16:9 Direct3D gameplay capture
  profiler-dark.png                              in-game Lua + Direct3D profiler
  d3d-approval.png                               Scripts tab, cropped to the badge rows
  puzzlepro-hud-1200.jpg / .webp                 PuzzlePRO HUD card shot
  nano-neon-1200.jpg / .webp                     Nano Neon card shot
  canvas-1200.jpg / .webp                        Canvas card shot
  cta-glow.jpg                                   decorative glow for the closing CTA
"""

from __future__ import annotations

import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "main page screenshots" / "DiscoBall.jpg"
OUT = ROOT / "assets" / "img"
D3D_SRC = ROOT / "main page screenshots"

# The raw Direct3D capture carries the tweaker's FPS watermark in the top strip.
# A 16:9 crop below it keeps the effect and the HUD's lower rows, and drops the
# number we do not want to turn into a performance claim.
D3D_HERO_CROP = (64, 72, 2496, 1440)  # 2432x1368
# The supplied Scripts-tab capture also shows a runtime warning below the badge
# rows. The crop stops above it; the full capture stays in main page screenshots/.
D3D_APPROVAL_CROP = (0, 0, 1398, 398)

# Card shots for the inner hub pages. Both are cut below the app's FPS watermark
# and the top HUD strip, then kept at 16:9; the raw captures stay beside them.
PAGE_SHOTS = [
    ("puzzlepro-hud", "puzzlepro-hud.jpg", (64, 72, 2496, 1440)),  # 2432x1368
    ("nano-neon", "nano-neon-discoball.jpg", (48, 54, 1872, 1080)),  # 1824x1026
    ("canvas", "canvas.jpg", (64, 72, 2496, 1440)),  # 2432x1368
]

TEAL = (45, 212, 191)
CYAN = (34, 211, 238)
VIOLET = (139, 92, 246)
DEEP = (16, 17, 20)


# --------------------------------------------------------------------------- helpers


def fit_width(img: Image.Image, width: int) -> Image.Image:
    height = round(img.height * width / img.width)
    return img.resize((width, height), Image.LANCZOS)


def radial(size: tuple[int, int], center: tuple[float, float], radius: float, color, strength: float):
    """A soft radial gradient as a float RGB array contribution."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = center[0] * w, center[1] * h
    d = np.sqrt(((xx - cx) / radius) ** 2 + ((yy - cy) / radius) ** 2)
    mask = np.clip(1.0 - d, 0.0, 1.0) ** 2
    out = np.zeros((h, w, 3), dtype=np.float32)
    for i in range(3):
        out[..., i] = mask * strength * (color[i] / 255.0)
    return out


def grain(size: tuple[int, int], amount: float = 0.035, seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    w, h = size
    # coarse blobs, then a fine pixel layer on top
    coarse = rng.normal(0.0, 1.0, (max(h // 4, 2), max(w // 4, 2))).astype(np.float32)
    coarse = np.array(
        Image.fromarray(
            ((coarse - coarse.min()) / (np.ptp(coarse) or 1) * 255).astype(np.uint8)
        ).resize((w, h), Image.BICUBIC),
        dtype=np.float32,
    )
    coarse = (coarse - coarse.mean()) / 255.0
    fine = rng.normal(0.0, 1.0, (h, w)).astype(np.float32)
    n = coarse * 1.6 + fine * 0.9
    return np.repeat(n[..., None] * amount, 3, axis=2)


def to_image(arr: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(arr, 0, 1).__mul__(255).astype(np.uint8), "RGB")


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    names = ["segoeuib.ttf", "seguibl.ttf"] if bold else ["segoeui.ttf", "segoeuil.ttf"]
    for name in names:
        path = pathlib.Path("C:/Windows/Fonts") / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


# --------------------------------------------------------------------------- assets


def make_hero() -> None:
    src = Image.open(SRC).convert("RGB")
    for width in (2560, 1600, 960):
        img = fit_width(src, width)
        img.save(OUT / f"hero-{width}.jpg", quality=84, optimize=True, progressive=True)
        img.save(OUT / f"hero-{width}.webp", quality=82, method=6)
        print(
            "hero",
            width,
            "->",
            (OUT / f"hero-{width}.jpg").stat().st_size // 1024,
            "KB jpg /",
            (OUT / f"hero-{width}.webp").stat().st_size // 1024,
            "KB webp",
        )


def make_og() -> None:
    """1200x630 link preview: gameplay crop on the right, title on the left."""
    w, h = 1200, 630
    src = Image.open(SRC).convert("RGB")
    # crop to the card's aspect, keeping the road and the score in frame
    target_ratio = w / h
    src_ratio = src.width / src.height
    if src_ratio > target_ratio:
        new_w = int(src.height * target_ratio)
        src = src.crop(((src.width - new_w) // 2, 0, (src.width + new_w) // 2, src.height))
    else:
        new_h = int(src.width / target_ratio)
        top = int((src.height - new_h) * 0.4)
        src = src.crop((0, top, src.width, top + new_h))
    base = np.array(src.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255.0

    # darken from the left so the type has a floor, and a little overall
    yy, xx = np.mgrid[0:h, 0:w]
    x = xx / w
    ramp = np.clip((0.72 - x) / 0.72, 0.0, 1.0) ** 1.35
    scrim = 1.0 - (0.94 * ramp)
    base *= scrim[..., None]
    base *= 0.72

    # teal bloom bottom-left, echoing the site's accent
    base += radial((w, h), (0.02, 0.95), 0.85 * w, TEAL, 0.30)
    base += radial((w, h), (0.10, 0.15), 0.6 * w, CYAN, 0.10)
    base += grain((w, h), 0.02, seed=11)

    img = to_image(base)
    d = ImageDraw.Draw(img, "RGBA")

    # accent rule + wordmark
    d.rectangle([72, 96, 72 + 44, 96 + 5], fill=TEAL + (255,))
    f_eyebrow = font(21, bold=True)
    d.text((72, 120), "AUDIOSURF TWEAKER", font=f_eyebrow, fill=(94, 234, 212, 255))

    f_title = font(76, bold=True)
    d.text((68, 176), "Audiosurf,", font=f_title, fill=(232, 233, 236, 255))
    d.text((68, 258), "tuned to you.", font=f_title, fill=(94, 234, 212, 255))

    f_sub = font(27)
    d.text((72, 372), "Skins  ·  Skies  ·  Scripts  ·  Playlists", font=f_sub, fill=(196, 198, 203, 255))

    f_small = font(22)
    d.text((72, 512), "A desktop tweaker and an in-game plugin for Audiosurf.", font=f_small, fill=(146, 151, 161, 255))

    # hairline frame
    d.rectangle([0, 0, w - 1, h - 1], outline=(232, 233, 236, 26), width=1)
    img.save(OUT / "og.jpg", quality=90, optimize=True, progressive=True)
    print("og ->", (OUT / "og.jpg").stat().st_size // 1024, "KB")


# In-game captures of shader skies, and the crop taken from each. The crop keeps
# the top half of the frame: the sky, and the top of the track. What it drops is
# the modded HUD along the bottom (song card, multiplier, skill rating) and, on
# the sides, the overlay pins.
SKY_SHOTS = [
    ("skybox-city", "skybox-city.jpg", (620, 0, 1900, 720)),
    ("skybox-aurora", "skybox-aurora.jpg", (330, 0, 1610, 720)),
]


def make_sky_shots() -> None:
    for name, source, box in SKY_SHOTS:
        img = Image.open(ROOT / "main page screenshots" / source).convert("RGB")
        img = img.crop(box)
        if img.size != (1280, 720):
            raise SystemExit(f"{source}: crop is {img.size}, expected 1280x720")
        img.save(OUT / f"{name}.jpg", quality=86, optimize=True, progressive=True)
        img.save(OUT / f"{name}.webp", quality=84, method=6)
        print(
            "sky",
            name,
            "->",
            (OUT / f"{name}.jpg").stat().st_size // 1024,
            "KB jpg /",
            (OUT / f"{name}.webp").stat().st_size // 1024,
            "KB webp",
        )


def make_d3d_shots() -> None:
    hero = Image.open(D3D_SRC / "d3d-hero.png").convert("RGB").crop(D3D_HERO_CROP)
    if hero.size != (2432, 1368):
        raise SystemExit(f"d3d-hero: crop is {hero.size}, expected 2432x1368")
    for width in (2432, 1200):
        img = hero if width == 2432 else fit_width(hero, width)
        img.save(OUT / f"d3d-chams-{width}.jpg", quality=84, optimize=True, progressive=True)
        img.save(OUT / f"d3d-chams-{width}.webp", quality=82, method=6)
        print(
            "d3d hero",
            width,
            "->",
            (OUT / f"d3d-chams-{width}.jpg").stat().st_size // 1024,
            "KB jpg /",
            (OUT / f"d3d-chams-{width}.webp").stat().st_size // 1024,
            "KB webp",
        )

    profiler = Image.open(D3D_SRC / "profiler-dark.png").convert("RGB")
    if profiler.size != (1312, 837):
        raise SystemExit(f"profiler-dark: size is {profiler.size}, expected 1312x837")
    profiler.save(OUT / "profiler-dark.png", optimize=True)

    approval = Image.open(D3D_SRC / "d3d-approval.png").convert("RGB").crop(D3D_APPROVAL_CROP)
    if approval.size != (1398, 398):
        raise SystemExit(f"d3d-approval: crop is {approval.size}, expected 1398x398")
    approval.save(OUT / "d3d-approval.png", optimize=True)
    print(
        "d3d UI ->",
        (OUT / "profiler-dark.png").stat().st_size // 1024,
        "KB profiler /",
        (OUT / "d3d-approval.png").stat().st_size // 1024,
        "KB approval",
    )


def make_page_shots() -> None:
    for name, source, box in PAGE_SHOTS:
        img = Image.open(D3D_SRC / source).convert("RGB").crop(box)
        ratio = img.width / img.height
        if abs(ratio - 16 / 9) > 0.001:
            raise SystemExit(f"{source}: crop is {img.size}, expected 16:9")
        img = fit_width(img, 1200)
        img.save(OUT / f"{name}-1200.jpg", quality=84, optimize=True, progressive=True)
        img.save(OUT / f"{name}-1200.webp", quality=82, method=6)
        print(
            "page shot",
            name,
            "->",
            (OUT / f"{name}-1200.jpg").stat().st_size // 1024,
            "KB jpg /",
            (OUT / f"{name}-1200.webp").stat().st_size // 1024,
            "KB webp",
        )


def make_cta_glow() -> None:
    """Wide, very soft teal bloom for the closing call to action."""
    w, h = 1600, 800
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0], base[..., 1], base[..., 2] = (DEEP[0] / 255, DEEP[1] / 255, DEEP[2] / 255)
    base += radial((w, h), (0.30, 0.55), 0.55 * w, TEAL, 0.55)
    base += radial((w, h), (0.62, 0.35), 0.45 * w, CYAN, 0.35)
    base += radial((w, h), (0.85, 0.85), 0.40 * w, VIOLET, 0.18)
    base += grain((w, h), 0.025, seed=5)
    img = to_image(base).filter(ImageFilter.GaussianBlur(2))
    img.save(OUT / "cta-glow.jpg", quality=80, optimize=True, progressive=True)
    print("cta ->", (OUT / "cta-glow.jpg").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    make_hero()
    make_og()
    make_sky_shots()
    make_d3d_shots()
    make_page_shots()
    make_cta_glow()
