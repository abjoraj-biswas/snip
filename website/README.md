# The Snip website

Plain HTML, CSS and one small script, with no framework. `index.html` follows the approved
design in `design/website/index.html`. Colours and sizes come from `design/tokens.json`
(through `css/tokens.css`, made by `node design/build-tokens.js`). The fonts are self-hosted
(`fonts/`, with their OFL licences). The only request to another site is the one to GitHub's
API for the latest release, so visitors aren't tracked.

`js/site.js` picks the download for the visitor's computer (Mac, Windows, or the Download
section for anything else) and fills in the real files, sizes and version from the latest
published release (kept for an hour). Without JavaScript, or if GitHub can't be reached,
every download link goes to the latest release page.

## Building: works on any domain

    node website/build.mjs

copies the site into `website/dist/` (not in git). Asset paths are relative, so the site works
at the root of any domain. The few places that need the full address (canonical link, Open
Graph and Twitter tags, `sitemap.xml`, the Sitemap line in `robots.txt`) say `{{SITE_URL}}`,
and the build fills it in from:

1. the `SITE_URL` environment variable, if set (Cloudflare Pages: it always wins)
2. otherwise `siteUrl` in `site.config.json`: https://getsnip.pages.dev
3. with `SITE_URL=none`: no address. The canonical and og:url tags and the sitemap are left
   out, and the sharing image is linked relatively

Cloudflare's `CF_PAGES_URL` isn't used, because it's each deployment's own address.

Fonts and images get `?v=<content hash>` so `_headers` can cache them for a year.

## Hosting

- **Cloudflare Pages** (the live site, https://getsnip.pages.dev): build command
  `node website/build.mjs`, output directory `website/dist`, optional environment variable
  `SITE_URL` (overrides `site.config.json`). `_headers` (caching and security headers) and
  `404.html` are copied along.
- **GitHub Pages** (spare): `.github/workflows/pages.yml`, run by hand only.

## Updating

| To update | Run |
|---|---|
| Colours or sizes | `node design/build-tokens.js` |
| Fonts | `python design/build-website-fonts.py <folder>` (needs `fonttools` and `brotli`) |
| Extension screenshots, sharing image | `node design/website-screenshots.mjs <shots folder>` (needs Playwright) |
| App screenshot | capture Snip.app with demo data, as described in `design/website-images.sh` |
| Images (WebP + PNG) | `design/website-images.sh <shots folder>` (needs `cwebp`, and Pillow for the app screenshot) |
| Version number | `node scripts/bump-version.mjs <version>` (also changes the website) |
| Test the downloads | `node website/build.mjs && node design/test-website.mjs` (mocked GitHub API) |

Screenshots of the site next to the design are in `screenshots/website/`.
