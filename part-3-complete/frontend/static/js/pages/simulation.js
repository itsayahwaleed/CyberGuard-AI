document.addEventListener('app:shell-ready', async function () {
  let pollTimer = null;

  document.getElementById('sim-banner-icon').innerHTML = icon('info');
  document.getElementById('sim-start-icon').innerHTML = icon('play');
  document.getElementById('sim-pause-icon').innerHTML = icon('pause');
  document.getElementById('sim-stop-icon').innerHTML = icon('stop');
  document.getElementById('sim-reset-icon').innerHTML = icon('refresh');

  await refreshStatus();

  document.getElementById('sim-start').addEventListener('click', () => runAction(Api.simStart));
  document.getElementById('sim-pause').addEventListener('click', () => runAction(Api.simPause));
  document.getElementById('sim-stop').addEventListener('click', () => runAction(Api.simStop));
  document.getElementById('sim-reset').addEventListener('click', async () => {
    const ok = await confirmModal({
      title: t('simulation.reset'),
      body: currentLang() === 'ar' ? 'سيتم مسح تقدم المحاكاة الحالي.' : 'This will clear the current simulation progress.',
      confirmLabel: t('simulation.reset'),
    });
    if (ok) runAction(Api.simReset);
  });

  async function runAction(apiFn) {
    clearPoll(); // cancel any in-flight auto-advance before this action's own result decides what happens next
    try {
      const status = await apiFn();
      renderStatus(status);
      // "start" processes one bounded batch per call and returns - if still
      // running, keep advancing automatically so the demo doesn't require
      // the user to repeatedly click Start.
      if (status.status === 'running') schedulePoll();
    } catch (err) {
      showApiError(err);
      showUnavailableIfApplicable(err);
    }
  }

  function schedulePoll() {
    clearPoll();
    pollTimer = setTimeout(async () => {
      try {
        const status = await Api.simStart();
        renderStatus(status);
        if (status.status === 'running') schedulePoll();
      } catch (err) {
        showApiError(err);
      }
    }, 500);
  }

  function clearPoll() {
    if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
  }

  async function refreshStatus() {
    try {
      const status = await Api.simStatus();
      renderStatus(status);
    } catch (err) {
      showUnavailableIfApplicable(err);
    }
  }

  function showUnavailableIfApplicable(err) {
    if (err instanceof ApiError && err.status === 503) {
      document.getElementById('sim-card').classList.add('hidden');
      document.getElementById('sim-unavailable').innerHTML = `
        <div class="state-box">
          ${icon('alertTriangle')}
          <div class="state-title" data-i18n="simulation.unavailable.title"></div>
          <div class="state-body">${escapeHtml(err.message)}</div>
        </div>`;
      applyTranslations();
    }
  }

  function renderStatus(status) {
    const dot = document.getElementById('sim-status-dot');
    dot.className = `sim-status-dot ${status.status}`;
    document.getElementById('sim-status-label').textContent = t('simulation.status.' + status.status, status.status);
    document.getElementById('sim-processed').textContent = fmtNumber(status.processed);
    document.getElementById('sim-total').textContent = fmtNumber(status.total);
    const pct = status.total > 0 ? Math.min(100, (status.processed / status.total) * 100) : 0;
    document.getElementById('sim-progress-fill').style.width = `${pct}%`;

    document.getElementById('sim-start').disabled = status.status === 'running';
    document.getElementById('sim-pause').disabled = status.status !== 'running';
    document.getElementById('sim-stop').disabled = status.status === 'stopped';
  }

  document.addEventListener('i18n:applied', refreshStatus);
});
