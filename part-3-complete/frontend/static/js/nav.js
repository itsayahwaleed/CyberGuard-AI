/**
 * Renders the sidebar nav items and wires up the topbar (theme/lang
 * toggles, user menu, mobile drawer) on every protected page. Each
 * protected HTML page includes the same shell markup (#sidebar,
 * #topbar with fixed ids) and calls `renderAppShell('detection')` after
 * `Auth.requireAuth()` succeeds.
 */
const NAV_ITEMS = [
  { id: 'dashboard', href: '/dashboard.html', icon: 'dashboard', labelKey: 'nav.dashboard' },
  { id: 'detection', href: '/detection.html', icon: 'radar', labelKey: 'nav.detection' },
  { id: 'alerts', href: '/alerts.html', icon: 'bell', labelKey: 'nav.alerts' },
  { id: 'analytics', href: '/analytics.html', icon: 'chart', labelKey: 'nav.analytics' },
  { id: 'simulation', href: '/simulation.html', icon: 'play', labelKey: 'nav.simulation' },
  { id: 'logs', href: '/logs.html', icon: 'logs', labelKey: 'nav.logs' },
  { id: 'users', href: '/users.html', icon: 'users', labelKey: 'nav.users', roles: ['admin'] },
  { id: 'system', href: '/system.html', icon: 'cpu', labelKey: 'nav.system' },
  { id: 'settings', href: '/settings.html', icon: 'settings', labelKey: 'nav.settings' }
];

function initials(name){
  if (!name) return '?';
  return name.trim().split(/\s+/).slice(0, 2).map(p => p[0]).join('').toUpperCase();
}

async function renderAppShell(activeId){
  const user = getCachedUser() || {};

  // Sidebar nav
  const navEl = document.getElementById('sidebar-nav');
  if (navEl){
    navEl.innerHTML = NAV_ITEMS
      .filter(item => !item.roles || item.roles.includes(user.role))
      .map(item => `
        <a class="nav-item ${item.id === activeId ? 'active' : ''}" href="${item.href}">
          ${icon(item.icon)}<span class="nav-label" data-i18n="${item.labelKey}"></span>
        </a>`)
      .join('');
  }

  // Topbar title
  const titleEl = document.getElementById('topbar-title');
  if (titleEl){
    const active = NAV_ITEMS.find(i => i.id === activeId);
    if (active) titleEl.setAttribute('data-i18n', active.labelKey);
  }

  // User chip
  const nameEl = document.getElementById('user-chip-name');
  const roleEl = document.getElementById('user-chip-role');
  const avatarEl = document.getElementById('user-avatar');
  if (nameEl) nameEl.textContent = user.name || user.email || '';
  if (roleEl) roleEl.setAttribute('data-i18n', user.role === 'admin' ? 'users.role.admin' : 'users.role.analyst');
  if (avatarEl) avatarEl.textContent = initials(user.name);

  wireTopbarInteractions();
  applyTranslations();

  // Best-effort background refresh - confirms the token is still valid
  // and keeps the cached name/role current without blocking render.
  try {
    const fresh = await Auth.refreshUser();
    if (nameEl) nameEl.textContent = fresh.name || fresh.email || '';
    if (roleEl) roleEl.setAttribute('data-i18n', fresh.role === 'admin' ? 'users.role.admin' : 'users.role.analyst');
    if (avatarEl) avatarEl.textContent = initials(fresh.name);
    applyTranslations();
    // Re-render nav in case the role changed since the cached copy.
    if (navEl && fresh.role !== user.role) renderAppShell(activeId);
  } catch {
    // apiFetch already redirects to login on 401; other errors are non-fatal here.
  }
}

function wireTopbarInteractions(){
  const shell = document.querySelector('.app-shell');

  const menuToggle = document.getElementById('menu-toggle');
  if (menuToggle) menuToggle.addEventListener('click', () => shell.classList.toggle('sidebar-open'));

  const overlay = document.getElementById('sidebar-overlay');
  if (overlay) overlay.addEventListener('click', () => shell.classList.remove('sidebar-open'));

  const collapseToggle = document.getElementById('collapse-toggle');
  if (collapseToggle) collapseToggle.addEventListener('click', () => shell.classList.toggle('sidebar-collapsed'));

  const themeBtn = document.getElementById('theme-toggle');
  if (themeBtn){
    themeBtn.innerHTML = `<span data-theme-icon></span>`;
    document.querySelector('[data-theme-icon]').innerHTML =
      (document.documentElement.getAttribute('data-theme') === 'dark') ? icon('sun') : icon('moon');
    themeBtn.addEventListener('click', toggleTheme);
  }

  const langBtn = document.getElementById('lang-toggle');
  if (langBtn){
    const label = document.getElementById('lang-current-label');
    if (label) label.textContent = currentLang().toUpperCase();
    langBtn.addEventListener('click', toggleLanguage);
  }

  const userChip = document.getElementById('user-chip');
  const userDropdown = document.getElementById('user-dropdown');
  if (userChip && userDropdown){
    userChip.addEventListener('click', (e) => {
      e.stopPropagation();
      userDropdown.classList.toggle('open');
    });
    document.addEventListener('click', () => userDropdown.classList.remove('open'));
  }

  const logoutBtn = document.getElementById('logout-btn');
  if (logoutBtn){
    logoutBtn.addEventListener('click', async (e) => {
      e.preventDefault();
      const ok = await confirmModal({
        title: t('nav.logout'),
        body: t('auth.login.subtitle') === t('auth.login.subtitle') ? (currentLang() === 'ar' ? 'هل تريد تسجيل الخروج؟' : 'Are you sure you want to log out?') : '',
        confirmLabel: t('nav.logout'),
        danger: false
      });
      if (ok) Auth.logout();
    });
  }
}
