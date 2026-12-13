#!/usr/bin/env node
/**
 * The appearance setting (lib/theme.js) in the popup and on every options tab.
 *
 *   PLAYWRIGHT_DIR=<folder with node_modules/playwright> node scripts/theme-screenshots.mjs
 *
 * For the OS set to light and to dark, and the choice System / Light / Dark:
 * screenshots into ../screenshots/theme/extension/ (or SHOTS_DIR), plus checks:
 * - the colours really follow the choice (and the OS for System)
 * - the choice is applied before the first paint, from the cached copy, even
 *   while chrome.storage hasn't answered yet (no flash of the wrong theme)
 * - the stored value wins over a stale cached copy
 * - a change in the popup shows at once on an open options page, and back
 * The chrome API is mocked (the pages are served from a stand-in website).
 */
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const EXT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const SHOTS = path.resolve(process.env.SHOTS_DIR || path.join(EXT, '..', 'screenshots', 'theme', 'extension'));
mkdirSync(SHOTS, { recursive: true });

async function loadPlaywright() {
  try {
    return await import('playwright');
  } catch {
    const dir = process.env.PLAYWRIGHT_DIR;
    if (!dir) throw new Error('Playwright not found: run with npx -p playwright, or set PLAYWRIGHT_DIR');
    return createRequire(path.join(dir, 'x.js'))('playwright');
  }
}
const { chromium } = await loadPlaywright();

let failed = 0;
function check(name, ok, detail = '') {
  if (!ok) failed++;
  console.log(`${ok ? '✓' : '✗'} ${name}${ok || detail === '' ? '' : `: ${JSON.stringify(detail)}`}`);
}
const problems = [];

const STATE = {
  enabled: true, paused: false, host: 'news.example.com', allowlist: ['github.com', 'youtube.com'],
  customBlock: ['ads.example.net'], allowlistDates: { 'github.com': '2026-12-01T12:00:00Z', 'youtube.com': '2026-12-02T12:00:00Z' },
  customBlockDates: { 'ads.example.net': '2026-12-03T12:00:00Z' }, totalBlocked: 18342, youtubeBlocked: 145,
  blockedToday: 1204, pageBlocked: 47, pageHost: 'news.example.com', firstUse: '2026-11-01T12:00:00Z'
};
const ABOUT = {
  version: '1.6.0', auto: true, checking: false, checkedAt: Date.parse('2026-12-09T11:55:00Z'), available: null, offered: null,
  release: null, page: '', installed: true, note: '', running: null, problem: null
};
function history() {
  const h = {};
  for (let i = 0; i < 40; i++) {
    const d = new Date(Date.parse('2026-12-09T12:00:00Z') - i * 864e5).toISOString().slice(0, 10);
    const total = Math.round(900 + 700 * Math.sin(i * 1.7) + 500 * Math.sin(i / 9) ** 2);
    h[d] = { total, youtube: Math.round(total * (0.1 + 0.08 * Math.sin(i))) };
  }
  return h;
}
const TABS = ['allowlist', 'custom', 'stats', 'backup', 'about'];
const BG = { light: 'rgb(245, 240, 232)', dark: 'rgb(22, 19, 15)' }; // --c-bg

/** A context whose pages share one mocked chrome.storage.local (like a real profile). */
async function context(browser, os, { stored, cached, storageHangs = false } = {}) {
  const ctx = await browser.newContext({ colorScheme: os, deviceScaleFactor: 2, reducedMotion: 'reduce', locale: 'en-US' });
  await ctx.route('http://snip.test/**', (route) =>
    route.fulfill({ path: path.join(EXT, decodeURIComponent(new URL(route.request().url()).pathname)) }));
  // the shared storage lives in the test; pages reach it through an exposed function
  const store = stored === undefined ? {} : { theme: stored };
  const pages = new Set();
  await ctx.exposeBinding('__storage', async ({ page }, op, data) => {
    if (op === 'get') return store;
    Object.assign(store, data);
    for (const p of pages) if (p !== page && !p.isClosed()) p.evaluate((d) => window.__changed(d), data).catch(() => {});
    return null;
  });
  ctx.on('page', (p) => {
    pages.add(p);
    p.on('pageerror', (e) => problems.push(e.message));
    p.on('console', (m) => { if (m.type() === 'error') problems.push(m.text()); });
  });
  await ctx.addInitScript(([s, h, a, cachedTheme, hang]) => {
    if (location.host !== 'snip.test') return; // the blank page before goto()
    if (cachedTheme !== null && !sessionStorage.getItem('seeded')) {
      localStorage.setItem('snip-theme', cachedTheme);
      sessionStorage.setItem('seeded', '1');
    }
    const listeners = [];
    window.__changed = (data) => {
      const changes = Object.fromEntries(Object.entries(data).map(([k, v]) => [k, { newValue: v }]));
      for (const fn of listeners) fn(changes, 'local');
    };
    window.chrome = {
      runtime: { sendMessage: async ({ type }) => {
        if (type === 'getUpdateState') return { ok: true, result: a };
        if (type === 'getHistory') return { ok: true, result: { today: '2026-12-09', history: h } };
        return { ok: true, result: s };
      } },
      tabs: { query: async () => [{ id: 1, url: 'https://news.example.com/' }] },
      storage: {
        local: {
          get: (key) => (hang ? new Promise(() => {}) : window.__storage('get').then((all) => ({ [key]: all[key] }))),
          set: (data) => window.__storage('set', data)
        },
        onChanged: { addListener: (fn) => listeners.push(fn) }
      }
    };
  }, [STATE, history(), ABOUT, cached ?? null, storageHangs]);
  return { ctx, store };
}

const colours = (page) => page.evaluate(() => ({
  theme: document.documentElement.dataset.theme ?? 'system',
  bg: getComputedStyle(document.body).backgroundColor
}));

async function openPopup(ctx) {
  const page = await ctx.newPage();
  await page.setViewportSize({ width: 320, height: 100 });
  await page.clock.setFixedTime(new Date('2026-12-09T12:00:00Z'));
  await page.goto('http://snip.test/popup/popup.html');
  await page.waitForSelector('#app:not([data-state="loading"])');
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(150);
  return page;
}
async function openOptions(ctx, tab) {
  const page = await ctx.newPage();
  await page.setViewportSize({ width: 1100, height: 720 });
  await page.clock.setFixedTime(new Date('2026-12-09T12:00:00Z'));
  await page.goto(`http://snip.test/options/options.html#${tab}`);
  await page.waitForSelector('#protection:not([data-state="loading"])');
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(150);
  return page;
}

const browser = await chromium.launch();

// 1. Screenshots: every OS setting × every choice
for (const os of ['light', 'dark']) {
  for (const theme of ['system', 'light', 'dark']) {
    const want = theme === 'system' ? os : theme;
    const { ctx } = await context(browser, os, { stored: theme, cached: theme });
    const popup = await openPopup(ctx);
    const c = await colours(popup);
    check(`popup, OS ${os}, ${theme}: ${want} colours`, c.bg === BG[want] && c.theme === theme, c);
    const label = await popup.getAttribute('#themeBtn', 'aria-label');
    check(`popup, OS ${os}, ${theme}: button says so`, label.startsWith(`Appearance: ${theme[0].toUpperCase()}${theme.slice(1)}.`), label);
    const icon = await popup.evaluate(() => [...document.querySelectorAll('#themeBtn svg')]
      .filter((s) => getComputedStyle(s).display !== 'none').map((s) => s.getAttribute('class')));
    check(`popup, OS ${os}, ${theme}: one icon, the right one`, icon.length === 1 && icon[0] === `i-${theme}`, icon);
    await popup.screenshot({ path: path.join(SHOTS, `popup-os-${os}-${theme}.png`), fullPage: true });
    await popup.close();
    for (const tab of TABS) {
      const page = await openOptions(ctx, tab);
      const o = await colours(page);
      if (o.bg !== BG[want]) check(`options ${tab}, OS ${os}, ${theme}: ${want} colours`, false, o);
      if (tab === 'about') {
        const pressed = await page.$$eval('#themeChoice [aria-pressed="true"]', (b) => b.map((x) => x.dataset.themeChoice));
        check(`options about, OS ${os}, ${theme}: "${theme}" selected`, pressed.length === 1 && pressed[0] === theme, pressed);
      }
      await page.screenshot({ path: path.join(SHOTS, `options-${tab}-os-${os}-${theme}.png`), fullPage: true });
      await page.close();
    }
    check(`options, OS ${os}, ${theme}: every tab in ${want} colours`, true);
    await ctx.close();
  }
}

// 2. Before first paint: from the cached copy, while storage hasn't answered
{
  const { ctx } = await context(browser, 'light', { stored: 'dark', cached: 'dark', storageHangs: true });
  const page = await ctx.newPage();
  const firstPaint = [];
  await page.addInitScript(() => {
    new MutationObserver((_, obs) => {
      if (document.body) { // the first moment there is anything to paint
        window.__atBody = document.documentElement.dataset.theme ?? 'system';
        obs.disconnect();
      }
    }).observe(document, { childList: true, subtree: true });
  });
  await page.goto('http://snip.test/popup/popup.html');
  firstPaint.push(await page.evaluate(() => window.__atBody));
  const c = await colours(page);
  check('no flash: dark is set before <body> exists, without waiting for storage', firstPaint[0] === 'dark' && c.bg === BG.dark, { firstPaint, c });
  await ctx.close();
}

// 3. The stored value wins over a stale cached copy (and fixes the copy)
{
  const { ctx } = await context(browser, 'dark', { stored: 'light', cached: 'dark' });
  const page = await openPopup(ctx);
  const c = await colours(page);
  const copy = await page.evaluate(() => localStorage.getItem('snip-theme'));
  check('stored "light" wins over a cached "dark"', c.theme === 'light' && c.bg === BG.light && copy === 'light', { c, copy });
  await ctx.close();
}

// 4. Nothing saved yet: System, following the OS
{
  const { ctx, store } = await context(browser, 'dark', {});
  const page = await openPopup(ctx);
  const c = await colours(page);
  check('nothing saved: System, dark like the OS, nothing written', c.theme === 'system' && c.bg === BG.dark && store.theme === undefined, { c, store });
  await ctx.close();
}

// 5. Live sync: popup → options and back, saved in storage
{
  const { ctx, store } = await context(browser, 'light', { stored: 'system', cached: 'system' });
  const options = await openOptions(ctx, 'about');
  const popup = await openPopup(ctx);
  await popup.click('#themeBtn'); // System → Light
  await popup.click('#themeBtn'); // Light → Dark
  await options.waitForFunction(() => document.documentElement.dataset.theme === 'dark', null, { timeout: 3000 }).catch(() => {});
  const o = await colours(options);
  const pressed = await options.$$eval('#themeChoice [aria-pressed="true"]', (b) => b.map((x) => x.dataset.themeChoice));
  check('popup button cycles System → Light → Dark and saves it', store.theme === 'dark', store);
  check('the open options page follows at once', o.theme === 'dark' && o.bg === BG.dark && pressed[0] === 'dark', { o, pressed });
  await options.click('#themeChoice [data-theme-choice="light"]');
  await popup.waitForFunction(() => document.documentElement.dataset.theme === 'light', null, { timeout: 3000 }).catch(() => {});
  const p = await colours(popup);
  const label = await popup.getAttribute('#themeBtn', 'aria-label');
  check('choosing Light in options shows at once in the popup', p.theme === 'light' && p.bg === BG.light && store.theme === 'light'
    && label === 'Appearance: Light. Click for Dark.', { p, store, label });
  await options.screenshot({ path: path.join(SHOTS, 'live-options-after.png'), fullPage: true });
  await popup.screenshot({ path: path.join(SHOTS, 'live-popup-after.png'), fullPage: true });
  await ctx.close();
}

await browser.close();
check('no errors on any page', problems.length === 0, problems.slice(0, 5));
console.log(failed ? `✗ ${failed} check(s) failed` : '✓ all checks passed');
console.log(`Screenshots: ${SHOTS}`);
process.exit(failed ? 1 : 0);
