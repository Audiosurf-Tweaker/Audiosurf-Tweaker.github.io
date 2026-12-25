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
index.html                 landing page, sections in reading order
scripts/index.html         scripts overview — the shipped pair and the org repositories
skyboxes/index.html        Canvas and Nano Neon overview
skins/index.html           the 17-pack bundled skin gallery
assets/
  css/fonts.css            @font-face for the two self-hosted families
  css/tokens.css           the design tokens: palette, type scale, spacing, motion
  css/site.css             landing page layout and components
  css/pages.css            inner pages: page head, hub cards, skin gallery
  js/main.js               header state, tabs, FAQ, copy, reveal, live version
  img/                     hero ladder, UI screenshots, generated art, page shots
  img/skins/               17 extracted skin covers (jpg + webp, 800×450)
  fonts/                   Inter and Space Grotesk, woff2, self-hosted
tools/
  make_assets.py           regenerates hero, OG, sky crops, D3D/page shots, CTA glow
  make_skin_previews.py    extracts covers from the BundledSkins archives
  stamp_assets.py          refreshes the ?v= content hash on every CSS/JS link
  shoot.mjs                renders the landing and hub pages to .preview/
  audit.py                 checks links, anchors, assets, alt text and ?v= hashes
  probe-metadata.py        calls TweakerNative's reader on synthetic audio, for diagnosis
main page screenshots/     raw captures used by the generators (not served by the page)
content-source/            git-ignored clones of org repos, the source for content passes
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

- **Copy** lives in `index.html` and the three `*/index.html` overview pages, in reading order.
- **Colors, spacing, radii, shadows** live in `assets/css/tokens.css`. Nothing in
  `site.css` hardcodes a color.
- **The download button** points at
  `…/Audiosurf-Tweaker-Nightly/releases/latest` in the markup, so it works with
  JavaScript off. On load, `main.js` asks the GitHub API for the newest release and
  upgrades every `[data-download-link]` to the direct `.zip`, while filling
  `[data-release-name]`, `[data-release-size]` and `[data-release-date]`. The static
  values in the HTML are the correct fallback when the API is rate-limited.
- **Cache busting.** GitHub Pages sends `Cache-Control: max-age=600` for every file. With no
  build step, the CSS and JS URLs used to survive a deploy unchanged, so a fresh HTML file
  could pair with a stylesheet cached from the previous deploy for up to ten minutes — the
  Direct3D first deploy showed exactly that. Every local stylesheet and script link now carries
  `?v=<sha256 prefix>`. After editing `fonts.css`, `tokens.css`, `site.css`, `pages.css` or
  `main.js`, run `python tools/stamp_assets.py` (it rewrites every page, subpages included) and
  `python tools/audit.py`; the audit fails if any value is missing or stale. A hard refresh
  clears a page that is already cached.
- **Screenshots** in the tab showcase are 1200×720 PNGs straight from
  `Docs/readme/*-dark.png` in the main repository. To refresh them:

  ```bash
  node -e "/* or just download each file from GitHub into assets/img/ */"
  ```

  Keep the same file names (`skin-changer-dark.png`, `colors-dark.png`,
  `quick-player-dark.png`, `command-and-control-dark.png`, `script-dev-dark.png`,
  `scripts-dark.png`, `settings-dark.png`) and the page picks them up unchanged.

### The Direct3D content pass (December 2026)

The nightly of 24 December 2026 (`nightly-20261224-11`, Lua API 11) is the build this pass
was written against. Since the previous content pass (30 November), the upstream docs at
`main` (`5cbc275`) gained the full Direct3D 9 scripting arc and its profiler:

- **`Docs/scripting/direct3d.md`** — the full guide: object and frame callbacks, scoped
  state, HLSL compilation and shader pairs, captured meshes, depth-aware postprocessing,
  silhouettes, render targets, offscreen passes and working Lua examples.
- **API 11 in `Docs/scripting/api-reference.md`** — `copy_mesh`, `bake_mesh`,
  `prepare_captured_batch`, `prepare_instances`, the draw calls that use them, and the
  limits that go with them.
- **`Docs/scripting/limits.md`** — the in-game Lua and Direct3D profiler
  (`Scripts → Profiler`): 15 seconds of completed frames, the slowest frame, per-callback
  timing, the `D3D details` table, and the note that GPU execution time is separate.
- **`Docs/scripting/authoring.md`** — the `direct3d` capability and its minimum API
  version; the reference adds the approval rule: a Direct3D script starts disabled, its
  approval is tied to the installed file's SHA-256, and disabling or changing the file
  clears it.

The page now carries that as a dedicated `#direct3d` section — three cards, the guide's
copyable first draw example (a pink viewport bar), an API 11 capability list, the profiler
callout, the approval note, and three real captures (a wide in-game shot and two UI
screenshots, see below). The copy changes touch the hero, the scriptable bento card, the
FAQ (leaderboards, coding, performance), the safety note and the metadata. The static
download fallbacks are set to `Nightly 20261224`, `292 MB`, `24 December 2026`; the live
GitHub lookup still replaces them at load.

Sources are in the git-ignored `content-source/tweaker/` (local clone of
`Audiosurf-Tweaker/Audiosurf-Tweaker@main`). Refresh it, then re-read the files above
before writing claims about a newer build.

`tools/shoot.mjs` includes `#direct3d` in the desktop run and captures its cards, hero
shot, code grid, profiler callout and both UI shots as element shots.

### Direct3D screenshots

The three supplied captures sit in `main page screenshots/` exactly as they arrived, and
`tools/make_assets.py` derives the web assets in `assets/img/` from them:

- `d3d-hero.png` (2560×1440) → `d3d-chams-{2432,1200}.{jpg,webp}`. Cropped to
  `(64, 72, 2496, 1440)` — 2432×1368, 16:9 — which drops the app's FPS watermark and the
  top HUD strip. It shows the `Chams` script's instanced, translucent player echoes.
- `profiler-dark.png` (1312×837) → `profiler-dark.png` (lossless, resaved). The overlay's
  **Scripts → Profiler** view with `Chams` selected and its D3D details table open.
- `d3d-approval.png` (1398×692) → `d3d-approval.png`, cropped to `(0, 0, 1398, 398)` to
  stop above the runtime warning line. The visible badge is `Dangerous Script`, the
  Scripts-tab marker for a script that requests Direct3D. The approval dialog itself is
  not pictured — only the badge and state rows are.

The optional before/after traffic-material shot (`d3d-material.png`) was not supplied and
is not on the page.

### Content overview pages: /scripts/, /skyboxes/, /skins/

Three static pages live beside the landing page and share its header, footer and design
tokens; `assets/css/pages.css` is loaded only on them. Their labels were written against
**Nightly 20261224** and the repositories as they stood on 2026-12-25:

- **`/scripts/`** — PuzzlePRO HUD and Uncoloured Particles are the bundled set named by the
  build. Chams (v0.13.2, API 11) and 3D Tweaks (v0.1.0, API 8) are experimental Direct3D
  scripts in their own repositories: `Scripts-n-Mods` gained Chams after the build, and
  3D Tweaks is a separate repo. Neither is labelled as shipped.
- **`/skyboxes/`** — Canvas ships in the build. Nano Neon is in the `Skyboxes` repository
  on main (the build's submodule pointer predates it); `Skyboxes` pins both. Nano Neon's
  in-game and shader-only captures come from its `media/` folder. Canvas has no capture
  in its repository: its card is a CSS colour panel drawn from the two halves its README
  describes, and the page says so in a footnote. A real Canvas screenshot is still
  welcome.
- **`/skins/`** — all 17 packs from `BundledSkins` (15 `.askin2`, 2 `.tasp`). Each cover
  is read from the archive's `manifest.json` (`Cover`, else the first `Previews` entry),
  cropped to 16:9 and written as 800×450 WebP + JPEG in `assets/img/skins/<slug>.*`.
  The browser only gets those static files; it never unpacks an archive. Refresh with:

  ```bash
  git clone --depth 1 https://github.com/Audiosurf-Tweaker/BundledSkins.git content-source/bundled-skins
  python tools/make_skin_previews.py
  ```

  The script prints each pack's name, format and preview count. The 17 cards in
  `skins/index.html` are hand-written, so update that list when a pack is added or renamed.
- **Card shots.** `main page screenshots/puzzlepro-hud.jpg` and `nano-neon-discoball.jpg`
  are the raw captures. `make_assets.py` crops both to 16:9 below the top HUD/FPS strip
  and writes `puzzlepro-hud-1200.*` / `nano-neon-1200.*`; the three
  `nano-neon-{quiet,level,up}.jpg` shader-only renders are copied from the Nano Neon
  repository as they are. Chams reuses the existing `d3d-chams-1200.*`; Uncoloured
  Particles and 3D Tweaks have no real capture and use the illustrated icon panels.
- **Tooling.** `audit.py` now scans all four HTML pages, checks cross-page anchors and
  the `?v=` hashes; `shoot.mjs` also renders the three hubs at 1440×900 and 390×844.
  The copy lives in each page's `index.html`.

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
  claiming scripts can rewrite the game's logic. The Direct3D page describes rendering — materials,
  geometry, render targets — and says that enabling such a script needs approval tied to the file's
  SHA-256. Approval is an acknowledgement, not an audit: the page does not call approved scripts safe.
- **No performance numbers.** The hero shot carries no FPS badge; the number baked into the
  screenshot's own watermark was the only "evidence", which is not evidence. The Direct3D gameplay
  capture is cropped below the app's FPS watermark for the same reason, and the profiler screenshot
  is one recorded sample, not a benchmark. The profiler copy quotes what it records (up to 15
  seconds, per-callback CPU time, the slowest frame) and says plainly that GPU execution time is a
  separate measurement; it promises no speed-up and no FPS.
- **Not every game mesh is capturable.** Capture is documented for main traffic (`#4339 / #4368`)
  and compatible main-player geometry; object postprocessing also reaches the road, lane and
  shoulder lines and puzzle tiles. The page says "supported source draw" where that matters and does
  not imply any arbitrary mesh can be copied or replaced.
- **The overview pages are a snapshot, not a live catalogue.** Shipping labels are tied to
  Nightly 20261224: only PuzzlePRO HUD, Uncoloured Particles and Canvas are named as in that
  build, Chams and 3D Tweaks are labelled org repositories, and Nano Neon is described as
  ahead of the build. Update those labels when a nightly changes rather than letting them
  imply more than the release carries. The Canvas panel is explicitly an illustration, not a
  capture.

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
`skybox-{city,aurora}.{jpg,webp}` from the two sky captures at 1280×720, cuts the 16:9
`d3d-chams-*.{jpg,webp}` ladder from `d3d-hero.png` and the badge-row
`d3d-approval.png`, copies the profiler screenshot, cuts the 1200 px
`puzzlepro-hud-1200.*` and `nano-neon-1200.*` card shots, and writes `og.jpg` and
`cta-glow.jpg`. Needs Pillow and NumPy. Skin covers have their own script
(`tools/make_skin_previews.py`) because their source is the BundledSkins archives.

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
it lives somewhere unusual. It also opens `/scripts/`, `/skyboxes/` and `/skins/` and
writes `full-<slug>-desktop.png` and `full-<slug>-mobile.png` for each.

## Credits

Audiosurf is made by Dylan Fitterer. Audiosurf Tweaker is a fan project and is not
affiliated with him or with Valve.

- Gameplay screenshots: the project's own captures — `DiscoBall.jpg` for the hero, the two
  sky shots cropped to the top half of the frame so the modded HUD stays out of the picture,
  and `d3d-hero.png` (Chams) cropped to 16:9 below the top HUD strip. The PuzzlePRO HUD
  capture comes from the `puzzlepro_hud` repository's docs; the Nano Neon gameplay and
  shader-only captures come from the `Nano-Neon` repository's `media/`.
- UI screenshots: `Docs/readme/` in the main repository, rendered by the project's
  `UiStand` test stand; the profiler and Scripts-tab captures were supplied by the project
  author and cropped as described above.
- Skin covers: the `Cover`/first `Previews` images inside each archive in `BundledSkins`,
  extracted by `tools/make_skin_previews.py`.
- Generated art, OG card and CTA glow: `tools/make_assets.py` (the Canvas colour panel is
  CSS in `pages.css`, not an image).
- Inter and Space Grotesk: SIL Open Font License, self-hosted.
