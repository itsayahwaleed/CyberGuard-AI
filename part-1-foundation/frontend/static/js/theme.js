/**
 * Light/dark theme engine. Persists the choice in localStorage and
 * applies data-theme on <html> (main.css reacts to it). On first visit
 * (no stored preference yet) it falls back to the OS-level preference
 * instead of hardcoding one theme.
 */
const THEME_STORAGE_KEY = 'cg_theme';

function getStoredTheme(){
  return localStorage.getItem(THEME_STORAGE_KEY);
}

function getPreferredTheme(){
  const stored = getStoredTheme();
  if (stored === 'light' || stored === 'dark') return stored;
  return window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches
    ? 'light'
    : 'dark';
}

function applyTheme(theme){
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem(THEME_STORAGE_KEY, theme);
  document.querySelectorAll('[data-theme-icon]').forEach(el => {
    el.innerHTML = theme === 'dark' ? icon('sun') : icon('moon');
  });
  document.dispatchEvent(new CustomEvent('theme:changed', { detail: { theme } }));
}

function initTheme(){
  applyTheme(getPreferredTheme());
}

function toggleTheme(){
  const current = document.documentElement.getAttribute('data-theme') || 'dark';
  applyTheme(current === 'dark' ? 'light' : 'dark');
}

/** Returns the two colors chart.js should use for the current theme (grid, text). */
function chartThemeColors(){
  const dark = (document.documentElement.getAttribute('data-theme') || 'dark') === 'dark';
  return {
    grid: dark ? 'rgba(255,255,255,0.06)' : 'rgba(16,24,40,0.08)',
    text: dark ? '#93a3bd' : '#48566e',
    brand: '#2bd4a3'
  };
}

// Apply theme immediately (before DOMContentLoaded) so there's no
// flash-of-wrong-theme on page load.
applyTheme(getPreferredTheme());
