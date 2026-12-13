document.addEventListener('app:shell-ready', async function () {
  await loadStatus();
  document.addEventListener('i18n:applied', loadStatus);

  async function loadStatus() {
    const apiEl = document.getElementById('status-api');
    const dbEl = document.getElementById('status-db');
    [apiEl, dbEl].forEach(el => { el.innerHTML = `<div class="skeleton skeleton-line" style="width:60%"></div>`; });

    try {
      const status = await Api.systemStatus();
      apiEl.innerHTML = statusBlock(status.api === 'running', t('system.status.running'));
      dbEl.innerHTML = statusBlock(status.database === 'connected', t('system.status.connected'), status.database !== 'connected' ? t('system.status.notInitialized') : null);
    } catch (err) {
      [apiEl, dbEl].forEach(el => errorState(el, err, loadStatus));
    }
  }

  function statusBlock(ok, okLabel, badLabel) {
    return `
      <div class="flex items-center gap-2">
        <span class="sim-status-dot ${ok ? 'running' : 'stopped'}"></span>
        <span class="badge ${ok ? 'badge-success' : 'badge-medium'}">${ok ? okLabel : (badLabel || okLabel)}</span>
      </div>`;
  }
});
