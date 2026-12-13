/**
 * i18n engine.
 *
 * Dictionaries live in /i18n/en.json and /i18n/ar.json (flat "a.b.c" keys).
 * Every page includes this script and calls `initI18n()` on load; every
 * element that should be translated carries `data-i18n="key"` (text
 * content), `data-i18n-placeholder="key"` (input placeholder), or
 * `data-i18n-title="key"` (title attribute). Language + resulting
 * document direction are persisted to localStorage so the whole app
 * (not just the current page) stays in sync on navigation.
 */
const I18N_STORAGE_KEY = 'cg_lang';
const RTL_LANGS = new Set(['ar']);

let _dict = {};
let _currentLang = 'en';

function t(key, fallback){
  return _dict[key] || fallback || key;
}

function getLang(){
  return localStorage.getItem(I18N_STORAGE_KEY) || 'en';
}

async function loadDictionary(lang){
  const res = await fetch(`/i18n/${lang}.json`, { cache: 'no-store' });
  if (!res.ok) throw new Error(`Failed to load ${lang} dictionary`);
  return res.json();
}

function applyDirection(lang){
  const dir = RTL_LANGS.has(lang) ? 'rtl' : 'ltr';
  document.documentElement.setAttribute('lang', lang);
  document.documentElement.setAttribute('dir', dir);
}

function applyTranslations(){
  document.querySelectorAll('[data-i18n]').forEach(el => {
    el.textContent = t(el.getAttribute('data-i18n'));
  });
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
    el.setAttribute('placeholder', t(el.getAttribute('data-i18n-placeholder')));
  });
  document.querySelectorAll('[data-i18n-title]').forEach(el => {
    el.setAttribute('title', t(el.getAttribute('data-i18n-title')));
  });
  document.dispatchEvent(new CustomEvent('i18n:applied'));
}

async function setLanguage(lang){
  if (!['en', 'ar'].includes(lang)) lang = 'en';
  _dict = await loadDictionary(lang);
  _currentLang = lang;
  localStorage.setItem(I18N_STORAGE_KEY, lang);
  applyDirection(lang);
  applyTranslations();
  const label = document.getElementById('lang-current-label');
  if (label) label.textContent = lang.toUpperCase();
}

async function initI18n(){
  applyDirection(getLang()); // set dir immediately (before fetch) to avoid a layout flash
  await setLanguage(getLang());
}

function toggleLanguage(){
  const next = _currentLang === 'en' ? 'ar' : 'en';
  setLanguage(next);
}

function currentLang(){
  return _currentLang;
}
