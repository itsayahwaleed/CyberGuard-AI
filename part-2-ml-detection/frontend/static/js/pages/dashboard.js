/**
 * Phase 1 dashboard: a welcome panel + real system health only
 * (API / Database / ML model), both read from the real /api/system/status
 * endpoint. Detection/Alert-based KPIs, charts, and the ML model
 * status are added once the ML pipeline and those features land in
 * later phases - this page never shows invented numbers in the
 * meantime.
 */
document.addEventListener('app:shell-ready', async function () {
  const params = new URLSearchParams(location.search);
  if (params.get('forbidden') === '1') {
    document.getElementById('forbidden-banner').innerHTML =
      `<div class="banner banner-critical">${icon('alertTriangle')}<span>${t('error.403.body')}</span></div>`;
  }

  await loadSystemHealth();
  document.addEventListener('i18n:applied', () => { loadSystemHealth(); });

  async function loadSystemHealth() {
    const wrap = document.getElementById('system-health-grid');
    try {
      const status = await Api.systemStatus();
      const chip = (label, ok, okLabel) => `
        <div class="kv-row">
          <span class="kv-key">${label}</span>
          <span class="kv-val"><span class="badge ${ok ? 'badge-success' : 'badge-critical'}">● ${ok ? okLabel : t('system.status.notTrained')}</span></span>
        </div>`;
      wrap.innerHTML =
        chip('API', status.api === 'running', t('system.status.running')) +
        chip(t('system.database') || 'Database', status.database === 'connected', t('system.status.connected')) +
        chip(t('system.mlModel') || 'ML Model', status.ml_model === 'loaded', t('system.status.loaded'));
    } catch (err) {
      wrap.innerHTML = `<div class="banner banner-neutral">${icon('info')}<span>${t('dashboard.healthUnavailable') || 'Could not load system health.'}</span></div>`;
    }
  }
});
