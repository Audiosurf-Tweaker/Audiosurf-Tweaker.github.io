# Audiosurf Tweaker — landing page

The marketing site for [Audiosurf Tweaker](https://github.com/Audiosurf-Tweaker/Audiosurf-Tweaker):
a desktop tweaker and an in-game plugin for the 2008 original.

Intended home: **https://audiosurf-tweaker.github.io** — this folder is meant to be the
contents of the `Audiosurf-Tweaker/Audiosurf-Tweaker.github.io` repository.

---

## Preview it locally

No build step, no dependencies, no `npm install`.

```bash
python -m http.server 8765
# then open http://127.0.0.1:8765/
```

Any static server works (`npx serve`, `php -S`, VS Code Live Server). Opening
`index.html` straight from disk mostly works too, except the clipboard button and
the live version badge, both of which need an `http://` origin.

## Publish it

1. Create the repository `Audiosurf-Tweaker.github.io` in the organization.
2. Push this folder to its `main` branch, at the repository root.
3. **Settings → Pages → Build and deployment → Source: Deploy from a branch**,
   branch `main`, folder `/ (root)`.
4. Add the custom domain later if you want one; `CNAME` is not included.

`.nojekyll` is present so Pages serves the folder verbatim. All asset paths are
relative, so the site also works under a sub-path if it ever needs to.

## What is in here

```
index.html                 the whole page, sections in reading order
assets/
  css/fonts.css            @font-face for the two self-hosted families
  css/tokens.css           the design tokens: palette, type scale, spacing, motion
  css/site.css             layout, components, one block per section
  js/main.js               header state, tabs, FAQ, copy, reveal, live version
  img/                     hero ladder (jpg + webp), UI screenshots, generated art
  fonts/                   Inter and Space Grotesk, woff2, self-hosted
tools/
  make_assets.py           regenerates the hero ladder, OG card, sky crops, CTA glow
  shoot.mjs                renders the page to .preview/ over the DevTools protocol
  audit.py                 checks local links, anchors, assets and alt text
  probe-metadata.py        calls TweakerNative's reader on synthetic audio, for diagnosis
main page screenshots/     the source gameplay screenshot (not referenced by the page)
url.txt                    the organization URL, kept for reference
```

## Design notes

**Graphics stack.** Hand-written HTML, one CSS token system and ~200 lines of vanilla
JS. For a single marketing page this is the best prettiness-to-responsibility ratio:
no toolchain to keep alive, no framework upgrade in two years, and GitHub Pages serves
it with zero configuration. Everything that *does* need a build — the images — is a
Python script you run when the art changes, not a step the visitor waits for.

**Palette.** `assets/css/tokens.css` is a direct translation of the app's own dark
theme:

| Site token | App resource | Value |
|---|---|---|
| `--bg` | `SurfaceMuted` | `#17181B` |
| `--surface-2` | `Surface` (cards) | `#24262B` |
| `--border` | `Border` | `#34373D` |
| `--text` | `TextPrimary` | `#E8E9EC` |
| `--muted` | `TextMuted` | `#9297A1` |
| `--accent` | `AccentPrimary` | `#2DD4BF` |
| `--accent-2` | `AccentSecondary` | `#22D3EE` |

Sources: `TweakerUI/Themes/NeutralColors.axaml` and `AccentColors.axaml`. Keeping the
site on the app's palette means a screenshot dropped anywhere sits on the same grays it
was rendered against.

Two deliberate departures, both commented where they live:

- The CTA gradient is one step darker than the app's `AccentButtonGradient`
  (`#0E7490 → #0F766E` instead of `#0891B2 → #0D9488`) so near-white body-size label
  text clears WCAG AA (~5.2:1 rather than ~3.6:1).
- Light theme is not implemented. The overlay is dark-only and the dark palette is what
  the project is recognized by; the site is written so a light set is one override block
  in `tokens.css`, not a rewrite.

**Type.** Space Grotesk for headlines, Inter for text, both self-hosted from
`assets/fonts/` (SIL Open Font License) — no third-party requests, no layout shift.

## Editing content

- **Copy** lives in `index.html`, in the order it appears on the page.
- **Colors, spacing, radii, shadows** live in `assets/css/tokens.css`. Nothing in
  `site.css` hardcodes a color.
- **The download button** points at
  `…/Audiosurf-Tweaker-Nightly/releases/latest` in the markup, so it works with
  JavaScript off. On load, `main.js` asks the GitHub API for the newest release and
  upgrades every `[data-download-link]` to the direct `.zip`, while filling
  `[data-release-name]`, `[data-release-size]` and `[data-release-date]`. The static
  values in the HTML are the correct fallback when the API is rate-limited.
- **Screenshots** in the tab showcase are 1200×720 PNGs straight from
  `Docs/readme/*-dark.png` in the main repository. To refresh them:

  ```bash
  node -e "/* or just download each file from GitHub into assets/img/ */"
  ```

  Keep the same file names (`skin-changer-dark.png`, `colors-dark.png`,
  `quick-player-dark.png`, `command-and-control-dark.png`, `script-dev-dark.png`,
  `scripts-dark.png`, `settings-dark.png`) and the page picks them up unchanged.

## What the page deliberately does not claim

Marketing copy drifts from the product faster than docs do, so the honest limits are stated in the
page itself and repeated here:

- **Skies are downloadable in a click; authoring one is not.** The page says it in one line: making a
  sky means programming (HLSL for the shader, Lua for cloud placement) or handing the job to an AI
  coding agent. The Skyboxes tab scaffolds the project, but the shader inside is still the work; the
  three "kinds" cards carry a `making it` line so the effort shows before the reader gets excited.
- **The AI agent kit needs an agent** — a Claude Code, Codex or Cursor subscription or API key. A kit
  for sky packages is described as *in development*, never as shipped.
- **There is no stable release.** The main repository publishes none; the Nightly repository is the
  only download. The page links to it and the FAQ explains why, instead of offering a "stable"
  download that does not exist. The app's own Nightly/Stable switch is mentioned — as a switch that
  currently finds nothing on the stable side, not as a download option here.
- **The Tweaker's own output is tools and cosmetics.** What someone writes themselves is their own
  responsibility: there is no sandbox against a malicious script, and the page says that rather than
  claiming scripts can rewrite the game's logic.
- **No performance numbers.** The hero shot carries no FPS badge; the number baked into the
  screenshot's own watermark was the only "evidence", which is not evidence.

If you add a feature block, check it against `Docs/` in the main repository before writing a verb
that promises work the user cannot do.

## Extension points

Planned, not built — each is marked in the source where it belongs.

1. **Community gallery** — a commented-out `<section id="gallery">` sits between the
   scripting and safety sections. The `.gallery` styles already exist; drop 16:9
   screenshots into `assets/img/gallery/`, uncomment, done.
2. **A real overlay screenshot** — the "Press Insert" card renders the overlay's tabs as
   a plain list rather than faking a capture. Swap `.overlay-demo` for a `.shot` with a
   real image; the grid gives it half the card already.
3. **More skies** — `assets/img/skybox-{city,aurora}.*` are two real captures. A third
   would be one more `<figure class="sky-shot">` in the same grid; keep the crop at the
   top half of the frame, where the modded HUD does not reach.
4. **Light theme** — override the custom properties in a `:root[data-theme="light"]`
   block and add a toggle in the header. The palette to use is the `Light` dictionary in
   `NeutralColors.axaml` / `AccentColors.axaml`.
5. **More app tabs** — the showcase is a `role="tablist"`; adding a sixth tab is one
   button plus one panel, and the arrow-key handling comes for free.
6. **A custom OG card per section** — `tools/make_assets.py` builds the single
   1200×630 `og.jpg`; the drawing code is short enough to copy for other cards.

## Regenerating the art

```bash
python tools/make_assets.py
```

Reads `main page screenshots/DiscoBall.jpg` and writes the hero ladder
(which are in `main page screenshots/` alongside it), crops
`skybox-{city,aurora}.{jpg,webp}` from the two sky captures at 1280×720, and writes `og.jpg` and
`cta-glow.jpg` into `assets/img/`. Needs Pillow and NumPy.

## Refreshing the UI screenshots

The seven app screenshots in `assets/img/` come from the project's own UiStand, not from manual
cropping. Refresh them when the app's interface changes:

```bash
# 1. the sources, with submodules (they are recursive; the demo project is nested twice)
git clone --recurse-submodules https://github.com/Audiosurf-Tweaker/Audiosurf-Tweaker.git _src/tweaker

# 2. the app, then the stand
dotnet build TweakerUI/TweakerUI.csproj -c Debug -p:Platform=x64
dotnet build Tools/UiStand/UiStand.csproj -c Debug -p:Platform=x64

# 3. run it, then copy the dark theme files
UiStand.exe readme <out-dir>          # from Tools/UiStand/bin/x64/Debug/net10.0-windows10.0.19041.0
cp <out-dir>/{skin-changer,colors,quick-player,command-and-control,script-dev,scripts,settings}-dark.png assets/img/
```

The stand needs `Skins\` next to `UiStand.exe` (from `BundledSkins` or any install), plus
`PluginPayload\` and `DevTools\` in `TweakerUI\bin\...` — a release zip has both, which is the
quickest way past a native build that will not configure without the DirectX/Quest3D SDKs.

Two things in `Tools/UiStand/ReadmeShots.cs` needed fixing for the 2026-11-30 refresh; both are
harness bugs, not app bugs, and worth sending upstream:

- `readme` copied only `DevTools\Binaries`, so Script Dev reported a missing AgentKit and printed a
  local path into the picture. Copying all of `DevTools` fixed it.
- The demo MP3s were one frame with a Xing header, which TagLib 2.3 refuses (`Unknown format`, no
  duration). Writing the whole CBR stream at 320 kbps fixed it — 128 kbps frames of the same shape
  are still rejected, which is why the stand writes 320.

`tools/probe-metadata.py` is what pinned the second one down: it builds the same synthetic files and
calls `TweakerNative.dll`'s `read_metadata` directly, so a format failure can be attributed without a
screenshot in the loop.

## Checking the layout

```bash
python -m http.server 8765 &
node tools/shoot.mjs .preview
```

`tools/shoot.mjs` drives headless Chrome over the DevTools protocol and writes
full-page and per-section PNGs — desktop (1440×900) and mobile (390×844) — plus a few
interaction states (a switched tab, an open FAQ answer, the mobile menu). `.preview/` is
git-ignored. It needs Node 22+ for the global `WebSocket`, and Chrome; set `CHROME=` if
it lives somewhere unusual.

## Credits

Audiosurf is made by Dylan Fitterer. Audiosurf Tweaker is a fan project and is not
affiliated with him or with Valve.

- Gameplay screenshots: the project's own captures — `DiscoBall.jpg` for the hero, and the two
  sky shots cropped to the top half of the frame so the modded HUD stays out of the picture.
- UI screenshots: `Docs/readme/` in the main repository, rendered by the project's
  `UiStand` test stand.
- Generated art, OG card and CTA glow: `tools/make_assets.py`.
- Inter and Space Grotesk: SIL Open Font License, self-hosted.
