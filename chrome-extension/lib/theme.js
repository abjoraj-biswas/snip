/**
 * Appearance: "system" (follow the OS), "light" or "dark".
 *
 * Load it as a plain <script> in <head>, before the stylesheets: it sets
 * <html data-theme> before anything is painted, so a page never flashes the
 * wrong colours. tokens.css does the rest ([data-theme] beats the OS setting).
 *
 * The setting lives in chrome.storage.local ("theme"). A copy in localStorage
 * (shared by the popup and the options page) is read synchronously at load;
 * the real value then confirms it. A change in one page shows at once in the
 * others (storage.onChanged).
 *
 * window.snipTheme: get(), set(theme), next(), onChange(fn), LABELS, NEXT
 */
(() => {
  const KEY = 'snip-theme';
  const LABELS = { system: 'System', light: 'Light', dark: 'Dark' };
  const NEXT = { system: 'light', light: 'dark', dark: 'system' };
  const valid = (v) => (Object.hasOwn(LABELS, v) ? v : 'system');
  const root = document.documentElement;
  const listeners = new Set();

  function apply(theme) {
    if (theme === 'system') delete root.dataset.theme;
    else root.dataset.theme = theme;
  }

  function cache(theme) {
    try { localStorage.setItem(KEY, theme); } catch { /* storage full or blocked: only the flash comes back */ }
  }

  let current = 'system';
  try { current = valid(localStorage.getItem(KEY)); } catch { /* ignore */ }
  apply(current);

  /** Show `theme` now; save it unless it came from storage. */
  function set(theme, save = true) {
    theme = valid(theme);
    const changed = theme !== current;
    current = theme;
    apply(theme);
    cache(theme);
    if (save) chrome.storage?.local.set({ theme });
    if (changed) for (const fn of listeners) fn(theme);
    return theme;
  }

  if (globalThis.chrome?.storage?.local) {
    chrome.storage.local.get('theme').then(({ theme }) => {
      if (theme === undefined) cache(current);
      else set(theme, false);
    }, () => {});
    chrome.storage.onChanged.addListener((changes, area) => {
      if (area === 'local' && changes.theme) set(changes.theme.newValue, false);
    });
  }

  window.snipTheme = {
    LABELS,
    NEXT,
    get: () => current,
    set: (theme) => set(theme),
    next: () => set(NEXT[current]),
    onChange: (fn) => { listeners.add(fn); },
  };
})();
