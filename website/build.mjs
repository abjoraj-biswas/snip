#!/usr/bin/env node
/*
 * website/build.mjs: build the site into website/dist/ for any host (Cloudflare Pages,
 * GitHub Pages, a plain web server). Plain Node, no dependencies.
 *
 *   node website/build.mjs
 *
 * The site's address goes into the few places that need an absolute URL (canonical link,
 * Open Graph and Twitter tags, sitemap.xml, the Sitemap line in robots.txt), written in the
 * sources as {{SITE_URL}}. It comes from, in this order:
 *   1. SITE_URL       the environment variable (set in Cloudflare Pages: it always wins)
 *   2. siteUrl        in website/site.config.json, the site's usual address
 *   3. nothing        with SITE_URL=none, or no siteUrl: the canonical and og:url tags and
 *                     the sitemap are left out, and the sharing image is linked relatively
 * Cloudflare's CF_PAGES_URL isn't used: it's each deployment's own address
 * (abc123.getsnip.pages.dev), and previews should point search engines at the real site.
 * Trailing slashes are removed, so https://snip.example/ and https://snip.example are the same.
 * If the address has a path (https://example.github.io/snip), {{BASE_PATH}} becomes that path
 * (/snip), for the 404 page, which can be shown at any depth and so links from the root.
 *
 * Fonts and images get ?v=<content hash> in the HTML and CSS that point at them, so _headers
 * can cache them for a year: a changed file gets a new URL.
 */
import { createHash } from 'node:crypto';
import { cpSync, existsSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SRC = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(SRC, 'dist');
const SKIP = new Set(['dist', 'build.mjs', 'site.config.json', 'README.md', '.DS_Store', 'node_modules']);
const TEXT = new Set(['.html', '.css', '.xml', '.txt', '.js']);
const PLACEHOLDER = /\{\{(SITE_URL|BASE_PATH)\}\}/;

function configUrl() {
  const file = path.join(SRC, 'site.config.json');
  if (!existsSync(file)) return '';
  return String(JSON.parse(readFileSync(file, 'utf8')).siteUrl || '');
}

function siteUrl() {
  const sources = [['SITE_URL', process.env.SITE_URL], ['site.config.json', configUrl()]];
  for (const [name, value] of sources) {
    const raw = (value || '').trim();
    if (!raw) continue;
    if (raw.toLowerCase() === 'none') break;  // build without an address
    let url;
    try { url = new URL(raw); } catch { url = null; }
    if (!url || !/^https?:$/.test(url.protocol) || url.search || url.hash) {
      console.warn(`build: ignoring ${name}=${raw} (expected an address like https://snip.example)`);
      continue;
    }
    return { from: name, url: `${url.origin}${url.pathname}`.replace(/\/+$/, ''), base: url.pathname.replace(/\/+$/, '') };
  }
  return { from: null, url: '', base: '' };
}

const hashes = new Map();
function version(rel) {
  if (!hashes.has(rel)) {
    const file = path.join(SRC, rel);
    hashes.set(rel, existsSync(file) ? createHash('sha256').update(readFileSync(file)).digest('hex').slice(0, 10) : null);
  }
  return hashes.get(rel);
}
// fonts/… and images/… references, as written in the HTML (fonts/x.woff2, /images/x.png,
// {{BASE_PATH}}/images/x.png) and the CSS (../fonts/x.woff2)
const ASSET = /((?:\.\.\/|\/)?)((?:fonts|images)\/[\w.-]+\.(?:woff2|png|webp|jpe?g|svg|ico))(?![\w?.-])/g;
const bust = (text) => text.replace(ASSET, (m, prefix, rel) => {
  const v = version(rel);
  return v ? `${prefix}${rel}?v=${v}` : m;
});

function transform(rel, text, site) {
  const ext = path.extname(rel);
  if (site.url) {
    text = text.replaceAll('{{SITE_URL}}', site.url).replaceAll('{{BASE_PATH}}', site.base);
  } else {
    text = text.replaceAll('{{BASE_PATH}}', '');
    if (ext === '.html') {
      // no address: drop the tags that must be absolute, keep the image tags relative
      text = text.replace(/^[ \t]*<link rel="canonical"[^>]*\{\{SITE_URL\}\}[^>]*>\r?\n/gm, '')
                 .replace(/^[ \t]*<meta property="og:url"[^>]*\{\{SITE_URL\}\}[^>]*>\r?\n/gm, '')
                 .replaceAll('{{SITE_URL}}/', '');
    } else if (rel === 'robots.txt') {
      text = text.replace(/^.*\{\{SITE_URL\}\}.*\r?\n?/gm, '').replace(/\n{3,}/g, '\n\n').replace(/\n+$/, '\n');
    }
  }
  if (ext === '.html' || ext === '.css') text = bust(text);
  return text;
}

const site = siteUrl();
rmSync(OUT, { recursive: true, force: true });
const written = [];
(function walk(dir) {
  for (const name of readdirSync(dir)) {
    if (SKIP.has(name)) continue;
    const abs = path.join(dir, name);
    const rel = path.relative(SRC, abs).split(path.sep).join('/');
    if (statSync(abs).isDirectory()) { walk(abs); continue; }
    if (rel === 'sitemap.xml' && !site.url) continue;  // a sitemap needs absolute addresses
    const dest = path.join(OUT, rel);
    if (TEXT.has(path.extname(name)) || name === '_headers') {
      const text = transform(rel, readFileSync(abs, 'utf8'), site);
      const left = text.match(PLACEHOLDER);
      if (left) { console.error(`build: ${rel} still contains ${left[0]}`); process.exit(1); }
      cpSync(abs, dest);  // creates the folder
      writeFileSync(dest, text);
    } else {
      cpSync(abs, dest);
    }
    written.push(rel);
  }
})(SRC);

console.log(site.url
  ? `build: website/dist for ${site.url} (from ${site.from}), ${written.length} files`
  : `build: website/dist without a site address: relative links, no canonical tag or sitemap, ${written.length} files`);
