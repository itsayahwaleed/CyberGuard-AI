document.addEventListener('app:shell-ready', async function () {
  const params = new URLSearchParams(location.search);
  if (params.get('forbidden') === '1'){
    document.getElementById('forbidden-banner').innerHTML =
      `<div class="banner banner-critical">${icon('alertTriangle')}<span>${t('error.403.body')}</span></div>`;
  }

  // ---- time range, auto refresh and "last updated" (preferences are remembered) ----
  const store = {
    get(k){ try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v){ try { localStorage.setItem(k, v); } catch (e) { /* storage unavailable */ } }
  };
  const REFRESH_MS = 15000;
  const state = {
    range: store.get('cg_dash_range') || 'all',
    from: store.get('cg_dash_from') || '',
    to: store.get('cg_dash_to') || '',
    auto: store.get('cg_dash_auto') === '1'
  };
  let timer = null;
  let busy = false;

  function rangeParams(){
    return state.range === 'custom'
      ? { range: 'custom', from: state.from, to: state.to }
      : { range: state.range };
  }

  function paintToolbar(){
    document.querySelectorAll('#range-seg [data-range]').forEach(b =>
      b.classList.toggle('active', b.dataset.range === state.range));
    document.getElementById('custom-range').classList.toggle('hidden', state.range !== 'custom');
    document.getElementById('range-from').value = state.from;
    document.getElementById('range-to').value = state.to;
    document.getElementById('auto-refresh').checked = state.auto;
  }

  function schedule(){
    if (timer) { clearInterval(timer); timer = null; }
    if (state.auto) timer = setInterval(() => { if (!document.hidden) loadAll(); }, REFRESH_MS);
  }

  document.querySelectorAll('#range-seg [data-range]').forEach(btn => {
    btn.addEventListener('click', () => {
      state.range = btn.dataset.range;
      store.set('cg_dash_range', state.range);
      paintToolbar();
      if (state.range !== 'custom') loadAll();
    });
  });
  document.getElementById('range-apply').addEventListener('click', () => {
    const from = document.getElementById('range-from').value;
    const to = document.getElementById('range-to').value;
    if (!from || !to || from > to) { showToast(t('dashboard.range.invalid'), 'error'); return; }
    if ((new Date(to) - new Date(from)) / 86400000 > 365) { showToast(t('dashboard.range.tooLong'), 'error'); return; }
    state.from = from; state.to = to;
    store.set('cg_dash_from', from); store.set('cg_dash_to', to);
    loadAll();
  });
  document.getElementById('auto-refresh').addEventListener('change', (e) => {
    state.auto = e.target.checked;
    store.set('cg_dash_auto', state.auto ? '1' : '0');
    schedule();
  });
  document.getElementById('refresh-now').addEventListener('click', () => loadAll());
  document.addEventListener('visibilitychange', () => { if (!document.hidden && state.auto) loadAll(); });
  window.addEventListener('pagehide', () => { if (timer) clearInterval(timer); });

  async function loadAll(){
    if (busy) return;
    busy = true;
    try {
      await Promise.all([loadKpis(), loadCharts(), loadRecentAlerts(), loadSystemHealth()]);
    } finally {
      busy = false;
    }
  }

  paintToolbar();
  await loadAll();
  schedule();

  document.addEventListener('theme:changed', () => { loadCharts(); });
  document.addEventListener('i18n:applied', () => { loadAll(); });

  async function loadKpis(){
    const grid = document.getElementById('kpi-grid');
    try {
      const summary = await Api.dashboardSummary(rangeParams());
      grid.innerHTML = `
        <div class="kpi-card">
          <div class="kpi-icon">${icon('radar')}</div>
          <div class="kpi-value">${fmtNumber(summary.total_traffic)}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.total"></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-icon crit">${icon('alertTriangle')}</div>
          <div class="kpi-value">${fmtNumber(summary.detected_attacks)}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.attacks"></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-icon">${icon('checkCircle')}</div>
          <div class="kpi-value">${fmtNumber(summary.benign_traffic)}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.benign"></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-icon warn">${icon('bell')}</div>
          <div class="kpi-value">${fmtNumber(summary.active_alerts)}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.alerts"></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-icon crit">${icon('alertTriangle')}</div>
          <div class="kpi-value">${fmtNumber(summary.critical_alerts)}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.criticalAlerts"></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-icon">${icon('radar')}</div>
          <div class="kpi-value">${summary.attack_rate === null ? '—' : fmtPercent(summary.attack_rate)}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.attackRate"></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-icon">${icon('cpu')}</div>
          <div class="kpi-value">${summary.average_confidence === null ? '—' : fmtPercent(summary.average_confidence)}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.avgConfidence"></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-icon ${summary.ml_model_available ? '' : 'warn'}">${icon('cpu')}</div>
          <div class="kpi-value" style="font-size:16px;">${summary.ml_model_available ? t('dashboard.model.loaded') : t('dashboard.model.notTrained')}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.model"></div>
        </div>`;
      applyTranslations();
      document.getElementById('last-updated').textContent =
        `${t('dashboard.lastUpdated')}: ${new Date(summary.generated_at).toLocaleTimeString()}`;
    } catch (err) {
      grid.innerHTML = '';
      errorState(grid, err, loadKpis);
    }
  }

  async function loadCharts(){
    const trafficCanvas = document.getElementById('traffic-chart');
    const severityCanvas = document.getElementById('severity-chart');
    const severityEmpty = document.getElementById('severity-empty');
    try {
      const charts = await Api.dashboardCharts(rangeParams());
      if (charts.attacks_over_time && charts.attacks_over_time.length){
        trafficCanvas.closest('.chart-wrap').querySelector('.state-box')?.remove();
        trafficCanvas.classList.remove('hidden');
        const pts = charts.attacks_over_time;
        const labels = pts.map(p => charts.bucket === 'hour' ? p.date.slice(11) : p.date);
        const cfg = lineChartConfig(labels, pts.map(p => p.count), t('dashboard.charts.total'));
        cfg.data.datasets.push({
          label: t('dashboard.charts.attacks'), data: pts.map(p => p.attacks),
          borderColor: '#f5455c', backgroundColor: 'rgba(245,69,92,0.10)', tension: 0.35, fill: true,
          pointRadius: 2, pointBackgroundColor: '#f5455c', borderWidth: 2
        });
        cfg.options.plugins.legend.display = true;
        renderChart(trafficCanvas, cfg);
      } else {
        trafficCanvas.classList.add('hidden');
        emptyState(trafficCanvas.parentElement, { titleKey: 'dashboard.empty.noData', iconName: 'radar' });
      }

      const sevKeys = Object.keys(charts.severity_distribution || {});
      if (sevKeys.length){
        severityCanvas.classList.remove('hidden');
        severityEmpty.classList.add('hidden');
        renderChart(severityCanvas, severityDoughnutConfig(charts.severity_distribution));
      } else {
        severityCanvas.classList.add('hidden');
        emptyState(severityEmpty, { titleKey: 'alerts.empty', iconName: 'bell' });
        severityEmpty.classList.remove('hidden');
      }
    } catch (err) {
      errorState(document.getElementById('traffic-chart-wrap'), err, loadCharts);
    }
  }

  async function loadRecentAlerts(){
    const body = document.getElementById('recent-alerts-body');
    skeletonRows(body, 4, 4);
    try {
      const result = await Api.listAlerts({ page: 1, per_page: 5 });
      if (!result.items.length){
        body.innerHTML = `<tr><td colspan="4"><div class="state-box" style="padding:24px;">${icon('inbox')}<div class="state-body">${t('alerts.empty')}</div></div></td></tr>`;
        return;
      }
      body.innerHTML = result.items.map(a => `
        <tr>
          <td><span class="badge ${severityBadgeClass(a.severity)}">${t(severityLabelKey(a.severity) || a.severity, a.severity)}</span></td>
          <td class="truncate" style="max-width:260px;">${escapeHtml(a.title)}</td>
          <td><span class="badge ${statusBadgeClass(a.status)}">${t('alerts.status.' + a.status, a.status)}</span></td>
          <td class="cell-mono">${fmtDateTime(a.created_at)}</td>
        </tr>`).join('');
    } catch (err) {
      body.innerHTML = '';
      errorState(body, err, loadRecentAlerts);
    }
  }

  async function loadSystemHealth(){
    const wrap = document.getElementById('system-health-grid');
    try {
      const status = await Api.systemStatus();
      const chip = (label, kind, text) => `
        <div class="flex items-center justify-between" style="padding:10px 0; border-bottom:1px solid var(--border);">
          <span class="text-dim" style="font-size:13px;">${label}</span>
          <span class="badge ${kind === 'ok' ? 'badge-success' : (kind === 'warn' ? 'badge-medium' : 'badge-critical')}">${text}</span>
        </div>`;
      const ds = { ready: ['ok', 'system.status.ready'], incomplete: ['warn', 'system.status.incomplete'], missing: ['bad', 'system.status.missing'] }[status.dataset] || ['warn', 'system.status.missing'];
      wrap.innerHTML =
        chip(t('system.api'), status.api === 'running' ? 'ok' : 'bad', status.api === 'running' ? t('system.status.running') : t('system.status.notInitialized')) +
        chip(t('system.database'), status.database === 'connected' ? 'ok' : 'bad', status.database === 'connected' ? t('system.status.connected') : t('system.status.notInitialized')) +
        chip(t('system.mlModel'), status.ml_model === 'loaded' ? 'ok' : 'warn', status.ml_model === 'loaded' ? t('system.status.loaded') : t('system.status.notTrained')) +
        chip(t('system.datasetCard'), ds[0], t(ds[1])) +
        chip(t('system.smtp'), status.smtp === 'configured' ? 'ok' : 'warn', status.smtp === 'configured' ? t('system.status.configured') : t('system.status.notConfigured'));
    } catch (err) {
      errorState(wrap, err, loadSystemHealth);
    }
  }
});
