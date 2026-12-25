/**
 * Render the landing page to PNGs through the Chrome DevTools Protocol.
 *
 *   node tools/shoot.mjs [outDir]
 *
 * Why not `chrome --screenshot`: the page's reveal animations are driven by
 * IntersectionObserver, which headless Chrome does not advance reliably when a
 * screenshot is taken with --virtual-time-budget. Over CDP we can wait for the
 * load event, force the reveal state, and capture the full page height — which
 * is what we actually want to review.
 *
 * Requires: Chrome on PATH-ish location below, Node 22+ (global WebSocket).
 * Runs outside the DSH file sandbox (Chrome needs to create IPC channels).
 */

import { spawn } from 'node:child_process';
import { mkdir, writeFile, rm } from 'node:fs/promises';
import path from 'node:path';

const CHROME =
  process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const BASE = process.env.BASE || 'http://127.0.0.1:8765/';
const PORT = Number(process.env.CDP_PORT || 9333);
const OUT = path.resolve(process.argv[2] || '.preview');
const PROFILE = path.join(OUT, '.chrome-profile');

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function waitForDevtools(timeoutMs = 20000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const response = await fetch(`http://127.0.0.1:${PORT}/json/version`);
      if (response.ok) return await response.json();
    } catch {
      /* not up yet */
    }
    await sleep(150);
  }
  throw new Error('DevTools endpoint did not come up');
}

class Cdp {
  constructor(url) {
    this.socket = new WebSocket(url);
    this.nextId = 1;
    this.pending = new Map();
    this.listeners = new Set();
    this.ready = new Promise((resolve, reject) => {
      this.socket.onopen = resolve;
      this.socket.onerror = reject;
    });
    this.socket.onmessage = (event) => {
      const message = JSON.parse(event.data);
      if (message.id && this.pending.has(message.id)) {
        const { resolve, reject } = this.pending.get(message.id);
        this.pending.delete(message.id);
        if (message.error) reject(new Error(message.error.message));
        else resolve(message.result);
        return;
      }
      if (message.method) {
        this.listeners.forEach((listener) => listener(message));
      }
    };
  }

  async send(method, params = {}, sessionId) {
    await this.ready;
    const id = this.nextId++;
    const payload = { id, method, params };
    if (sessionId) payload.sessionId = sessionId;
    const promise = new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
    });
    this.socket.send(JSON.stringify(payload));
    return promise;
  }

  once(method, sessionId, timeoutMs = 15000) {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.listeners.delete(listener);
        reject(new Error(`Timed out waiting for ${method}`));
      }, timeoutMs);
      const listener = (message) => {
        if (message.method !== method) return;
        if (sessionId && message.sessionId !== sessionId) return;
        clearTimeout(timer);
        this.listeners.delete(listener);
        resolve(message.params);
      };
      this.listeners.add(listener);
    });
  }
}

async function main() {
  await mkdir(OUT, { recursive: true });
  await rm(PROFILE, { recursive: true, force: true });

  const chrome = spawn(
    CHROME,
    [
      '--headless=new',
      '--no-sandbox',
      '--disable-gpu',
      '--disable-crash-reporter',
      '--disable-breakpad',
      '--hide-scrollbars',
      '--no-first-run',
      '--no-default-browser-check',
      `--user-data-dir=${PROFILE}`,
      `--remote-debugging-port=${PORT}`,
      'about:blank',
    ],
    { stdio: 'ignore' }
  );

  try {
    const version = await waitForDevtools();
    const cdp = new Cdp(version.webSocketDebuggerUrl);

    const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
    const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });

    await cdp.send('Page.enable', {}, sessionId);
    await cdp.send('Runtime.enable', {}, sessionId);
    await cdp.send(
      'Page.addScriptToEvaluateOnNewDocument',
      {
        source: `window.__errs = [];
          addEventListener('error', (e) => window.__errs.push('error: ' + (e.message || e.type)));
          addEventListener('unhandledrejection', (e) => window.__errs.push('rejection: ' + e.reason));`,
      },
      sessionId
    );

    const viewport = async (width, height) => {
      await cdp.send(
        'Emulation.setDeviceMetricsOverride',
        { width, height, deviceScaleFactor: 1, mobile: width < 700 },
        sessionId
      );
    };

    const navigate = async (url) => {
      const loaded = cdp.once('Page.loadEventFired', sessionId, 20000);
      await cdp.send('Page.navigate', { url }, sessionId);
      await loaded;
      // fonts, the hero image and the deferred script all settle here; lazy
      // images are forced eager so a full-page capture does not photograph
      // empty frames that a real visitor would see filled in.
      await cdp.send(
        'Runtime.evaluate',
        {
          expression: `(async () => {
            document.querySelectorAll('img[loading="lazy"]').forEach((img) => { img.loading = 'eager'; });
            if (document.fonts) await document.fonts.ready;
            await Promise.all(Array.from(document.images).map((img) =>
              img.complete ? Promise.resolve() : new Promise((resolve) => {
                img.addEventListener('load', resolve, { once: true });
                img.addEventListener('error', resolve, { once: true });
              })
            ));
            await new Promise((r) => setTimeout(r, 250));
            document.querySelectorAll('.reveal').forEach((el) => el.classList.add('is-in'));
            await new Promise((r) => setTimeout(r, 450));
          })()`,
          awaitPromise: true,
        },
        sessionId
      );
    };

    const measure = async (label) => {
      const { result } = await cdp.send(
        'Runtime.evaluate',
        {
          expression: `JSON.stringify({
            vh: innerHeight,
            hero: (() => { const r = document.querySelector('.hero').getBoundingClientRect(); return { h: Math.round(r.height), top: Math.round(r.top) }; })(),
            inner: (() => { const r = document.querySelector('.hero__inner').getBoundingClientRect(); return { h: Math.round(r.height), top: Math.round(r.top) }; })(),
            copy: (() => { const r = document.querySelector('.hero__copy').getBoundingClientRect(); return { h: Math.round(r.height), top: Math.round(r.top) }; })(),
            doc: document.documentElement.scrollHeight
          })`,
          returnByValue: true,
        },
        sessionId
      );
      console.log(`  measure ${label}: ${result.value}`);
    };

    const checkErrors = async () => {
      const { result } = await cdp.send(
        'Runtime.evaluate',
        { expression: 'JSON.stringify(window.__errs || [])', returnByValue: true },
        sessionId
      );
      const errors = JSON.parse(result.value || '[]');
      console.log(
        errors.length ? `  !! page errors: ${errors.join(' | ')}` : '  page errors: none'
      );
    };

    const screenshot = async (file) => {
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' }, sessionId);
      await writeFile(path.join(OUT, file), Buffer.from(data, 'base64'));
      console.log(`  ${file}`);
    };

    const fullPage = async (file) => {
      // Walk the page once so Chrome rasterises every band: a
      // captureBeyondViewport taken from the top can otherwise photograph
      // images that were loaded but never painted.
      await cdp.send(
        'Runtime.evaluate',
        {
          expression: `(async () => {
            document.documentElement.style.scrollBehavior = 'auto';
            const step = Math.round(innerHeight * 0.8);
            for (let y = 0; y < document.body.scrollHeight; y += step) {
              window.scrollTo(0, y);
              await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 40)));
            }
            window.scrollTo(0, 0);
            await new Promise((r) => setTimeout(r, 400));
          })()`,
          awaitPromise: true,
        },
        sessionId
      );

      const metrics = await cdp.send('Page.getLayoutMetrics', {}, sessionId);
      const size = metrics.cssContentSize;
      const { data } = await cdp.send(
        'Page.captureScreenshot',
        {
          format: 'png',
          captureBeyondViewport: true,
          clip: { x: 0, y: 0, width: size.width, height: size.height, scale: 1 },
        },
        sessionId
      );
      await writeFile(path.join(OUT, file), Buffer.from(data, 'base64'));
      console.log(`  ${file} (${Math.round(size.width)}x${Math.round(size.height)})`);
    };

    const scrollTo = async (selector, offset = 76) => {
      await cdp.send(
        'Runtime.evaluate',
        {
          expression: `(() => {
            document.documentElement.style.scrollBehavior = 'auto';
            const el = ${selector ? `document.querySelector(${JSON.stringify(selector)})` : 'null'};
            const top = el ? el.getBoundingClientRect().top + window.scrollY - ${offset} : 0;
            window.scrollTo(0, Math.max(0, top));
            return window.scrollY;
          })()`,
        },
        sessionId
      );
      await sleep(240);
    };

    const section = async (file, selector, offset = 76) => {
      await scrollTo(selector, offset);
      await screenshot(file);
    };

    const click = async (selector) => {
      await cdp.send(
        'Runtime.evaluate',
        {
          expression: `(() => {
            const el = document.querySelector(${JSON.stringify(selector)});
            if (!el) return 'missing';
            el.click();
            return 'ok';
          })()`,
          returnByValue: true,
        },
        sessionId
      );
      await sleep(420);
    };

    /** Capture one element, with a little air around it, regardless of scroll. */
    const elementShot = async (file, selector, pad = 24) => {
      const { result } = await cdp.send(
        'Runtime.evaluate',
        {
          expression: `(() => {
            const el = document.querySelector(${JSON.stringify(selector)});
            if (!el) return null;
            const r = el.getBoundingClientRect();
            return JSON.stringify({
              x: r.x + window.scrollX, y: r.y + window.scrollY,
              w: r.width, h: r.height
            });
          })()`,
          returnByValue: true,
        },
        sessionId
      );
      if (!result.value) {
        console.log(`  ${file}: selector not found (${selector})`);
        return;
      }
      const box = JSON.parse(result.value);
      const { data } = await cdp.send(
        'Page.captureScreenshot',
        {
          format: 'png',
          captureBeyondViewport: true,
          clip: {
            x: Math.max(0, box.x - pad),
            y: Math.max(0, box.y - pad),
            width: box.w + pad * 2,
            height: box.h + pad * 2,
            scale: 1,
          },
        },
        sessionId
      );
      await writeFile(path.join(OUT, file), Buffer.from(data, 'base64'));
      console.log(`  ${file}`);
    };

    // ---------------------------------------------------------------- desktop
    console.log('desktop 1440x900');
    await viewport(1440, 900);
    await navigate(BASE);
    await measure('desktop');
    await checkErrors();
    await fullPage('full-desktop.png');
    await section('d-01-hero.png', null);
    for (const [file, selector] of [
      ['d-02-features.png', '#features'],
      ['d-03-app.png', '#app'],
      ['d-04-overlay.png', '#overlay'],
      ['d-05-skies.png', '#skies'],
      ['d-06-scripting.png', '#scripting'],
      ['d-07-direct3d.png', '#direct3d'],
      ['d-08-safety.png', '#safety'],
      ['d-09-download.png', '#download'],
      ['d-10-faq.png', '#faq'],
      ['d-11-library.png', '#library'],
    ]) {
      await section(file, selector);
    }

    console.log('interaction states');
    await scrollTo('#app');
    await click('#tab-colors');
    await screenshot('x-01-tab-colors.png');
    await scrollTo('#faq');
    await click('.faq details:nth-of-type(2) summary');
    await screenshot('x-02-faq-open.png');

    console.log('components');
    await elementShot('e-skies-note.png', '#skies .note');
    await elementShot('e-skies-kinds.png', '#skies .kinds');
    await elementShot('e-sky-shots.png', '#skies .sky-shots');
    await elementShot('e-sky-caption.png', '#skies .caption');
    await elementShot('e-agent-callout.png', '.agent-callout');
    await elementShot('e-bento-script.png', '#features .bento__card:nth-child(4)');
    await elementShot('e-d3d-kinds.png', '#direct3d .kinds');
    await elementShot('e-d3d-hero-shot.png', '#direct3d .d3d-hero-shot');
    await elementShot('e-d3d-grid.png', '#direct3d .d3d-grid');
    await elementShot('e-d3d-callout.png', '#direct3d .d3d-callout');
    await elementShot('e-d3d-profiler-shot.png', '#direct3d .d3d-profiler-shot');
    await elementShot('e-d3d-note.png', '#direct3d .d3d-note');
    await elementShot('e-d3d-approval-shot.png', '#direct3d .d3d-approval-shot');
    await elementShot('e-library.png', '#library .kinds');
    // The accordion closes the previous answer, so each capture follows its own click.
    for (const index of [1, 3, 5, 7]) {
      await click(`.faq__item:nth-child(${index}) summary`);
      await elementShot(`e-faq-${index}.png`, `.faq__item:nth-child(${index})`);
    }

    // ----------------------------------------------------------------- mobile
    console.log('mobile 390x844');
    await viewport(390, 844);
    await navigate(BASE);
    await fullPage('full-mobile.png');
    await section('m-01-hero.png', null, 0);
    await section('m-02-features.png', '#features');
    await section('m-03-app.png', '#app');
    await section('m-04-overlay.png', '#overlay');
    await section('m-05-download.png', '#download');
    await section('m-06-skies.png', '#skies', 20);
    await elementShot('m-e-direct3d.png', '#direct3d');
    await elementShot('m-e-d3d-hero-shot.png', '#direct3d .d3d-hero-shot');
    await elementShot('m-e-d3d-grid.png', '#direct3d .d3d-grid');
    await elementShot('m-e-agent.png', '.agent-callout');
    await elementShot('m-e-skies-note.png', '#skies .note');
    await scrollTo(null);
    await click('.nav-toggle');
    await screenshot('x-03-mobile-menu.png');

    // ------------------------------------------------------------ hub pages
    await viewport(1440, 900);
    for (const slug of ['scripts', 'skyboxes', 'skins']) {
      console.log(`hub ${slug} 1440x900`);
      await navigate(`${BASE}${slug}/`);
      await checkErrors();
      await fullPage(`full-${slug}-desktop.png`);
      await section(`h-${slug}-desktop.png`, null, 0);
    }

    await viewport(390, 844);
    for (const slug of ['scripts', 'skyboxes', 'skins']) {
      console.log(`hub ${slug} 390x844`);
      await navigate(`${BASE}${slug}/`);
      await fullPage(`full-${slug}-mobile.png`);
      await section(`h-${slug}-mobile.png`, null, 0);
    }
  } finally {
    chrome.kill();
    await rm(PROFILE, { recursive: true, force: true }).catch(() => {});
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
