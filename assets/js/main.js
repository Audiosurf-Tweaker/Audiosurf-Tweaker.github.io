/* ============================================================================
   Audiosurf Tweaker — landing page behavior
   ----------------------------------------------------------------------------
   No framework, no build step, no dependencies. Everything here is progressive:
   with JavaScript off the page still reads, links and downloads — this file only
   adds state (a header that reacts to scroll), the tab widget, the copy button,
   the FAQ accordion and a live version badge for the nightly download.
   ============================================================================ */

(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ------------------------------------------------------------- the header */

  const header = $('#site-header');
  const onScroll = () => {
    if (!header) return;
    header.classList.toggle('is-scrolled', window.scrollY > 8);
  };
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  /* ------------------------------------------------------- the mobile menu */

  const navToggle = $('.nav-toggle');
  const mobileNav = $('#mobile-nav');

  const setMenu = (open) => {
    if (!navToggle || !mobileNav) return;
    mobileNav.hidden = !open;
    navToggle.setAttribute('aria-expanded', String(open));
    navToggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    $('use', navToggle)?.setAttribute('href', open ? '#i-close' : '#i-menu');
    document.documentElement.classList.toggle('is-menu-open', open);
  };

  navToggle?.addEventListener('click', () => setMenu(mobileNav.hidden));
  $$('a', mobileNav || document.createElement('div')).forEach((link) =>
    link.addEventListener('click', () => setMenu(false))
  );

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && mobileNav && !mobileNav.hidden) {
      setMenu(false);
      navToggle?.focus();
    }
  });

  window.addEventListener('resize', () => {
    if (window.innerWidth > 1040) setMenu(false);
  });

  /* ------------------------------------------------------ reveal on scroll */

  const revealables = $$('.reveal');

  // Anything already on screen when the page settles is shown immediately. This
  // covers deep links (#skies and friends), a restored scroll position, and any
  // browser that delivers its first IntersectionObserver pass late — without it
  // those sections would stay invisible until something forced a reflow.
  const revealInView = () => {
    const limit = window.innerHeight * 0.96;
    revealables.forEach((element) => {
      if (element.classList.contains('is-in')) return;
      const rect = element.getBoundingClientRect();
      if (rect.top < limit && rect.bottom > 0) element.classList.add('is-in');
    });
  };

  if (reduceMotion || !('IntersectionObserver' in window)) {
    revealables.forEach((element) => element.classList.add('is-in'));
  } else {
    const revealObserver = new IntersectionObserver(
      (entries, observer) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add('is-in');
          observer.unobserve(entry.target);
        });
      },
      { rootMargin: '0px 0px -6% 0px', threshold: 0.06 }
    );
    revealables.forEach((element) => revealObserver.observe(element));

    window.addEventListener('load', revealInView);
    window.setTimeout(revealInView, 240);
  }

  /* --------------------------------------------------- the tabbed showcase */

  $$('[data-tabs]').forEach((root) => {
    const tabs = $$('[role="tab"]', root);
    const panels = tabs.map((tab) => document.getElementById(tab.getAttribute('aria-controls')));

    const select = (index, moveFocus) => {
      tabs.forEach((tab, i) => {
        const active = i === index;
        tab.setAttribute('aria-selected', String(active));
        tab.tabIndex = active ? 0 : -1;
      });
      panels.forEach((panel, i) => {
        if (panel) panel.hidden = i !== index;
      });
      if (moveFocus) tabs[index].focus();
    };

    tabs.forEach((tab, index) => {
      tab.addEventListener('click', () => select(index, false));
      tab.addEventListener('keydown', (event) => {
        let next = null;
        if (event.key === 'ArrowRight') next = (index + 1) % tabs.length;
        else if (event.key === 'ArrowLeft') next = (index - 1 + tabs.length) % tabs.length;
        else if (event.key === 'Home') next = 0;
        else if (event.key === 'End') next = tabs.length - 1;
        if (next === null) return;
        event.preventDefault();
        select(next, true);
      });
    });
  });

  /* --------------------------------------------------------- copy a snippet */

  $$('[data-copy]').forEach((button) => {
    button.addEventListener('click', async () => {
      const source = $(button.getAttribute('data-copy'));
      if (!source) return;
      const text = source.innerText;
      const label = $('span', button);
      const original = label ? label.textContent : '';

      try {
        await navigator.clipboard.writeText(text);
      } catch {
        // clipboard API needs a secure context; file:// previews fall back here
        const scratch = document.createElement('textarea');
        scratch.value = text;
        scratch.setAttribute('readonly', '');
        scratch.style.position = 'fixed';
        scratch.style.opacity = '0';
        document.body.appendChild(scratch);
        scratch.select();
        document.execCommand('copy');
        scratch.remove();
      }

      if (label) label.textContent = 'Copied';
      button.classList.add('is-done');
      window.clearTimeout(button._reset);
      button._reset = window.setTimeout(() => {
        button.classList.remove('is-done');
        if (label) label.textContent = original;
      }, 2200);
    });
  });

  /* --------------------------------------------------------- the FAQ accordion */

  const faqItems = $$('.faq details');
  faqItems.forEach((item) => {
    item.addEventListener('toggle', () => {
      if (!item.open) return;
      faqItems.forEach((other) => {
        if (other !== item) other.open = false;
      });
    });
  });

  /* ------------------------------------------------- latest nightly metadata
     The download buttons ship with a static, working link to
     /releases/latest. This upgrades them to the direct .zip and fills in the
     build name, size and date — and gives up quietly if the API is rate-limited
     or offline, because the static values are already correct enough. */

  const RELEASES_API =
    'https://api.github.com/repos/Audiosurf-Tweaker/Audiosurf-Tweaker-Nightly/releases?per_page=1';
  const CACHE_KEY = 'ast:latest-nightly';
  const CACHE_TTL = 30 * 60 * 1000;

  const readCache = () => {
    try {
      const cached = JSON.parse(sessionStorage.getItem(CACHE_KEY) || 'null');
      if (!cached || Date.now() - cached.at > CACHE_TTL) return null;
      return cached.release;
    } catch {
      return null;
    }
  };

  const writeCache = (release) => {
    try {
      sessionStorage.setItem(CACHE_KEY, JSON.stringify({ at: Date.now(), release }));
    } catch {
      /* storage disabled — the page still works, it just asks again next time */
    }
  };

  const formatSize = (bytes) =>
    bytes ? `${Math.round(bytes / 1024 / 1024)} MB` : null;

  const applyRelease = (release) => {
    if (release.url) {
      $$('[data-download-link]').forEach((link) => {
        link.href = release.url;
      });
    }
    $$('[data-release-name]').forEach((node) => {
      if (release.name) node.textContent = release.name;
    });
    $$('[data-release-size]').forEach((node) => {
      const size = formatSize(release.size);
      if (size) node.textContent = size;
    });
    $$('[data-release-date]').forEach((node) => {
      if (!release.published) return;
      const date = new Date(release.published);
      if (Number.isNaN(date.getTime())) return;
      node.textContent = new Intl.DateTimeFormat('en-GB', {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
        // The tag is a UTC date (nightly-YYYYMMDD); formatting in the visitor's
        // zone would show a different day than the build is called.
        timeZone: 'UTC',
      }).format(date);
    });
  };

  const loadRelease = async () => {
    const cached = readCache();
    if (cached) {
      applyRelease(cached);
      return;
    }

    try {
      const response = await fetch(RELEASES_API, {
        headers: { Accept: 'application/vnd.github+json' },
      });
      if (!response.ok) return;
      const payload = await response.json();
      const latest = Array.isArray(payload) ? payload[0] : payload;
      if (!latest) return;

      const asset = (latest.assets || []).find(
        (candidate) => candidate.name && candidate.name.toLowerCase().endsWith('.zip')
      );
      const release = {
        name: latest.name || latest.tag_name,
        url: asset ? asset.browser_download_url : latest.html_url,
        size: asset ? asset.size : null,
        published: latest.published_at,
      };
      applyRelease(release);
      writeCache(release);
    } catch {
      /* offline or rate-limited: keep the static values in the markup */
    }
  };

  loadRelease();

  /* ------------------------------------------------------------- scrollspy */

  const navLinks = $$('.nav__link');
  const navTargets = new Map(
    navLinks.map((link) => [link.getAttribute('href').slice(1), link])
  );
  // Observe every section, not just the ones in the nav: when the reader is in
  // "How it works" or the download block, no nav item should stay highlighted.
  const sections = $$('main section[id]');

  if (sections.length && 'IntersectionObserver' in window) {
    const spy = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const active = navTargets.get(entry.target.id) || null;
          navLinks.forEach((link) => link.classList.toggle('is-active', link === active));
        });
      },
      { rootMargin: '-45% 0px -50% 0px', threshold: 0 }
    );
    sections.forEach((section) => spy.observe(section));
  }

  /* ------------------------------------------------------------------ year */

  const year = $('#year');
  if (year) year.textContent = String(new Date().getFullYear());
})();
