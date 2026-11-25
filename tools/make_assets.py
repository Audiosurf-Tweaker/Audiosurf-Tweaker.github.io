"""Generate the landing page's raster assets from the source screenshot.

Run from the repo root:  python tools/make_assets.py

Inputs
  main page screenshots/DiscoBall.jpg   the one gameplay screenshot (2560x1440)

Outputs (assets/img/)
  hero-2560.jpg / hero-1600.jpg / hero-960.jpg   srcset ladder for the hero
  og.jpg                                        1200x630 social preview card
  sky-aurora.jpg                                 decorative "shader sky" artwork
  cta-glow.jpg                                   decorative glow for the closing CTA
"""

from __future__ import annotations

import math
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "main page screenshots" / "DiscoBall.jpg"
OUT = ROOT / "assets" / "img"

TEAL = (45, 212, 191)
CYAN = (34, 211, 238)
VIOLET = (139, 92, 246)
MAGENTA = (236, 72, 153)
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


def smooth_noise_1d(n: int, scale: int, seed: int) -> np.ndarray:
    """Value noise in [0,1] along x, smooth enough to read as a curtain edge."""
    rng = np.random.default_rng(seed)
    control = rng.random(max(n // scale, 2) + 2)
    x = np.linspace(0, len(control) - 2, n)
    i = np.floor(x).astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return control[i] * (1 - f) + control[i + 1] * f


def make_sky() -> None:
    """A 21:9 aurora plate: dark zenith, curtains of light, dark ground.

    Art-directed rather than simulated - this is the section's artwork, standing
    in for the sky screenshots the project does not have yet. Sized to the frame
    it is shown in (21:9), so nothing gets cropped away by object-fit.
    """
    w, h = 1680, 720

    # --- vertical base: near-black zenith, a teal-ish horizon glow, dark ground
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    zenith = np.array([4, 6, 9], dtype=np.float32) / 255
    horizon = np.array([10, 26, 26], dtype=np.float32) / 255
    ground = np.array([3, 5, 7], dtype=np.float32) / 255
    glow = np.exp(-((t - 0.58) / 0.24) ** 2)
    base = zenith + (horizon - zenith) * glow[..., None]
    base = base + (ground - base) * np.clip((t - 0.66) / 0.34, 0, 1)[..., None]
    base = np.repeat(base, w, axis=1).astype(np.float32)

    yy, xx = np.mgrid[0:h, 0:w]
    ty = yy / h

    # --- curtains: wide gaussian bands waved along x, plus a few filaments
    #     (colour, baseline y, amplitude, thickness px, intensity, noise scale, seed)
    curtains = [
        ((45, 212, 191), 0.44, 0.11, 86, 0.80, 200, 1),
        ((34, 211, 238), 0.53, 0.08, 48, 0.70, 130, 2),
        ((94, 234, 212), 0.34, 0.13, 26, 0.50, 95, 3),
        ((139, 92, 246), 0.62, 0.06, 78, 0.34, 240, 4),
        ((236, 72, 153), 0.71, 0.04, 44, 0.24, 150, 5),
    ]
    for color, base_y, amp, thick, power, scale, seed in curtains:
        wave = (smooth_noise_1d(w, scale, seed) - 0.5) * 2.0
        wave += 0.40 * np.sin(np.linspace(0, math.tau * 1.6, w) + seed)
        centre = (base_y + wave * amp) * h
        d = (yy - centre[None, :]) / thick
        band = np.exp(-(d**2))
        falloff = np.clip((0.76 - ty) / 0.50, 0, 1) ** 1.15
        band *= falloff
        col = np.array(color, dtype=np.float32) / 255
        base += band[..., None] * col[None, None, :] * power

    # thin, brighter filaments: this is what makes it read as a shader rather
    # than a blurred gradient
    for seed, base_y, amp, thick, power in [
        (11, 0.47, 0.09, 7, 0.34),
        (12, 0.39, 0.12, 5, 0.26),
        (13, 0.58, 0.05, 4, 0.18),
    ]:
        wave = (smooth_noise_1d(w, 140, seed) - 0.5) * 2.0
        wave += 0.5 * np.sin(np.linspace(0, math.tau * 2.3, w) + seed)
        centre = (base_y + wave * amp) * h
        line = np.exp(-(((yy - centre[None, :]) / thick) ** 2))
        line *= np.clip((0.74 - ty) / 0.5, 0, 1)
        base += line[..., None] * np.array([0.55, 1.0, 0.95], dtype=np.float32)[None, None, :] * power

    # --- bloom, then hard vignette so the rounded card melts into the page
    base += radial((w, h), (0.46, 0.50), 0.34 * w, TEAL, 0.12)
    vx, vy = (xx / w - 0.5) * 1.1, (ty - 0.5) * 1.25
    vig = np.clip(1.0 - np.sqrt(vx**2 + vy**2) * 1.15, 0.0, 1.0) ** 1.6
    base *= vig[..., None]

    # --- stars in the upper third
    rng = np.random.default_rng(21)
    stars = np.zeros((h, w), dtype=np.float32)
    for _ in range(420):
        sx, sy = int(rng.integers(0, w)), int(rng.integers(0, int(h * 0.66)))
        a = float(rng.uniform(0.12, 0.7)) * max(0.0, 1.0 - sy / (h * 0.66))
        stars[sy, sx] += a
    stars = np.array(
        Image.fromarray((np.clip(stars, 0, 1) * 255).astype(np.uint8))
        .filter(ImageFilter.GaussianBlur(0.5))
        .resize((w, h)),
        dtype=np.float32,
    )[:, :, None] / 255.0
    base += stars * np.array([0.7, 1.0, 0.98], dtype=np.float32)[None, None, :]

    base += grain((w, h), 0.02, seed=3)
    img = to_image(base)
    img.save(OUT / "sky-aurora.jpg", quality=90, optimize=True, progressive=True)
    print("sky ->", (OUT / "sky-aurora.jpg").stat().st_size // 1024, "KB")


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
    make_sky()
    make_cta_glow()
