document.addEventListener('app:shell-ready', async function () {
  const TOAST_PREF_KEY = 'cg_toast_enabled';

  renderProfile();
  syncAppearanceToggle();
  syncLanguageToggle();
  syncToastPref();
  await maybeLoadAdminSettings();

  document.addEventListener('theme:changed', syncAppearanceToggle);
  document.addEventListener('i18n:applied', () => { syncLanguageToggle(); renderProfile(); });

  document.querySelectorAll('#appearance-toggle [data-theme-choice]').forEach(btn => {
    btn.addEventListener('click', () => applyTheme(btn.dataset.themeChoice));
  });
  document.querySelectorAll('#language-toggle [data-lang-choice]').forEach(btn => {
    btn.addEventListener('click', () => setLanguage(btn.dataset.langChoice));
  });
  document.getElementById('toast-pref-toggle').addEventListener('change', (e) => {
    localStorage.setItem(TOAST_PREF_KEY, e.target.checked ? '1' : '0');
  });

  function renderProfile() {
    const user = getCachedUser() || {};
    document.getElementById('profile-kv').innerHTML = `
      <div class="kv-row"><span class="kv-key">${t('common.name')}</span><span class="kv-val">${escapeHtml(user.name || '—')}</span></div>
      <div class="kv-row"><span class="kv-key">${t('common.email')}</span><span class="kv-val mono">${escapeHtml(user.email || '—')}</span></div>
      <div class="kv-row"><span class="kv-key">${t('common.role')}</span><span class="kv-val"><span class="badge badge-neutral">${t('users.role.' + user.role, user.role || '—')}</span></span></div>
    `;
    document.getElementById('profile-note-icon').innerHTML = icon('info');
    document.getElementById('notif-note-icon').innerHTML = icon('info');
  }

  function syncAppearanceToggle() {
    const current = document.documentElement.getAttribute('data-theme') || 'dark';
    document.querySelectorAll('#appearance-toggle [data-theme-choice]').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.themeChoice === current);
    });
  }

  function syncLanguageToggle() {
    document.querySelectorAll('#language-toggle [data-lang-choice]').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.langChoice === currentLang());
    });
  }

  function syncToastPref() {
    const enabled = localStorage.getItem(TOAST_PREF_KEY) !== '0';
    document.getElementById('toast-pref-toggle').checked = enabled;
  }

  async function maybeLoadAdminSettings() {
    const user = getCachedUser();
    if (!user || user.role !== 'admin') return;

    const card = document.getElementById('admin-system-settings-card');
    card.classList.remove('hidden');

    try {
      const settings = await Api.getSettings();
      document.getElementById('setting-system-name').value = settings.system_name || '';
      document.getElementById('setting-threshold').value = settings.detection_threshold || '';
    } catch (err) {
      showApiError(err);
    }

    document.getElementById('system-settings-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await Api.updateSettings({
          system_name: document.getElementById('setting-system-name').value,
          detection_threshold: document.getElementById('setting-threshold').value,
        });
        showToast(t('toast.settingsSaved'), 'success');
      } catch (err) {
        showApiError(err);
      }
    });
  }
});
