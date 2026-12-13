document.addEventListener('app:shell-ready', async function () {
  await Promise.all([loadAttackStats(), loadTrafficChart(), loadSeverityChart(), loadModelPerformance(), loadModelDetails()]);

  document.addEventListener('theme:changed', () => { loadTrafficChart(); loadSeverityChart(); });
  document.addEventListener('i18n:applied', () => { loadTrafficChart(); loadSeverityChart(); loadModelPerformance(); loadModelDetails(); });

  async function loadAttackStats() {
    const grid = document.getElementById('attack-stats-grid');
    try {
      const stats = await Api.analyticsAttacks();
      grid.innerHTML = `
        <div class="kpi-card">
          <div class="kpi-icon">${icon('radar')}</div>
          <div class="kpi-value">${fmtNumber(stats.total_detections)}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.total"></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-icon crit">${icon('alertTriangle')}</div>
          <div class="kpi-value">${fmtNumber(stats.attacks)}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.attacks"></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-icon">${icon('checkCircle')}</div>
          <div class="kpi-value">${fmtNumber(stats.benign)}</div>
          <div class="kpi-label" data-i18n="dashboard.kpi.benign"></div>
        </div>`;
      applyTranslations();
    } catch (err) {
      grid.innerHTML = '';
      errorState(grid, err, loadAttackStats);
    }
  }

  async function loadTrafficChart() {
    const canvas = document.getElementById('analytics-traffic-chart');
    const wrap = document.getElementById('traffic-wrap');
    try {
      const points = await Api.analyticsTraffic();
      if (!points.length) {
        wrap.innerHTML = '';
        emptyState(wrap, { titleKey: 'analytics.empty', iconName: 'chart' });
        return;
      }
      if (!wrap.querySelector('canvas')) wrap.innerHTML = '<canvas id="analytics-traffic-chart"></canvas>';
      renderChart(document.getElementById('analytics-traffic-chart'), lineChartConfig(
        points.map(p => p.date), points.map(p => p.count), t('dashboard.kpi.total')
      ));
    } catch (err) {
      wrap.innerHTML = '';
      errorState(wrap, err, loadTrafficChart);
    }
  }

  async function loadSeverityChart() {
    const wrap = document.getElementById('sev-wrap');
    try {
      const charts = await Api.dashboardCharts();
      const dist = charts.severity_distribution || {};
      if (!Object.keys(dist).length) {
        wrap.innerHTML = '';
        emptyState(wrap, { titleKey: 'alerts.empty', iconName: 'bell' });
        return;
      }
      if (!wrap.querySelector('canvas')) wrap.innerHTML = '<canvas id="analytics-severity-chart"></canvas>';
      renderChart(document.getElementById('analytics-severity-chart'), severityDoughnutConfig(dist));
    } catch (err) {
      wrap.innerHTML = '';
      errorState(wrap, err, loadSeverityChart);
    }
  }

  async function loadModelPerformance() {
    const wrap = document.getElementById('model-performance-body');
    try {
      const perf = await Api.analyticsModelPerformance();
      if (!perf) {
        emptyState(wrap, { titleKey: 'analytics.modelPerformance.empty', iconName: 'cpu' });
        return;
      }
      wrap.innerHTML = `
        <div class="grid grid-kpi">
          <div class="kpi-card"><div class="kpi-value">${fmtPercent(perf.accuracy)}</div><div class="kpi-label" data-i18n="analytics.metric.accuracy"></div></div>
          <div class="kpi-card"><div class="kpi-value">${fmtPercent(perf.precision)}</div><div class="kpi-label" data-i18n="analytics.metric.precision"></div></div>
          <div class="kpi-card"><div class="kpi-value">${fmtPercent(perf.recall)}</div><div class="kpi-label" data-i18n="analytics.metric.recall"></div></div>
          <div class="kpi-card"><div class="kpi-value">${fmtPercent(perf.f1_score)}</div><div class="kpi-label" data-i18n="analytics.metric.f1"></div></div>
        </div>
        <div class="text-dim mt-3" style="font-size:12.5px;">${t('analytics.metric.trainedAt')}: <span class="mono">${fmtDateTime(perf.trained_at)}</span> · <span class="mono">${escapeHtml(perf.model_name)}</span></div>`;
      applyTranslations();
    } catch (err) {
      errorState(wrap, err, loadModelPerformance);
    }
  }

  function bars(items, valueFmt) {
    const max = Math.max(...items.map(i => i.value), 1);
    return items.map(i => `
      <div class="bar-row">
        <span class="bar-name mono" title="${escapeHtml(i.name)}">${escapeHtml(i.name)}</span>
        <span class="bar-track"><span class="bar-fill" style="display:block;width:${Math.max(2, (i.value / max) * 100)}%"></span></span>
        <span class="bar-val mono">${valueFmt(i.value)}</span>
      </div>`).join('');
  }

  async function loadModelDetails() {
    const body = document.getElementById('model-details-body');
    try {
      const m = await Api.modelInfo();
      if (!m.available) { body.innerHTML = ''; emptyState(body, { titleKey: 'analytics.modelPerformance.empty', iconName: 'cpu' }); return; }

      let matrix = '';
      if (m.confusion_matrix && m.confusion_matrix_labels) {
        const L = m.confusion_matrix_labels, C = m.confusion_matrix;
        const cell = (r, c) => `<div class="cm-cell ${r === c ? 'cm-ok' : 'cm-bad'} mono">${fmtNumber(C[r][c])}</div>`;
        matrix = `
          <h4 style="margin:0 0 8px;">${t('analytics.confusion')}</h4>
          <div class="cm-grid">
            <div class="cm-head">${t('analytics.actual')} ↓ / ${t('analytics.predicted')} →</div>
            <div class="cm-head mono">${escapeHtml(L[0])}</div><div class="cm-head mono">${escapeHtml(L[1])}</div>
            <div class="cm-head mono">${escapeHtml(L[0])}</div>${cell(0, 0)}${cell(0, 1)}
            <div class="cm-head mono">${escapeHtml(L[1])}</div>${cell(1, 0)}${cell(1, 1)}
          </div>`;
      }

      const perClass = Object.entries(m.per_class || {}).map(([label, v]) => `
        <tr><td class="mono">${escapeHtml(label)}</td><td class="mono">${fmtPercent(v.precision)}</td>
        <td class="mono">${fmtPercent(v.recall)}</td><td class="mono">${fmtPercent(v.f1)}</td><td class="mono">${fmtNumber(v.support)}</td></tr>`).join('');

      const feats = bars((m.top_features || []).map(f => ({ name: f.feature, value: f.importance })), v => (v * 100).toFixed(1) + '%');
      const dist = Object.entries(m.training_label_distribution || {}).sort((a, b) => b[1] - a[1]).slice(0, 8)
        .map(([name, value]) => ({ name: name.replace(/\uFFFD/g, '-'), value }));

      body.innerHTML = `
        <div class="grid grid-2">
          <div>${matrix}
            ${perClass ? `<h4 style="margin:18px 0 8px;">${t('analytics.perClass')}</h4>
            <div class="table-wrap"><table class="data-table"><thead><tr>
              <th>${t('analytics.col.class')}</th><th>${t('analytics.metric.precision')}</th><th>${t('analytics.metric.recall')}</th><th>${t('analytics.metric.f1')}</th><th>${t('analytics.col.support')}</th>
            </tr></thead><tbody>${perClass}</tbody></table></div>` : ''}
          </div>
          <div>
            ${feats ? `<h4 style="margin:0 0 8px;">${t('analytics.topFeatures')}</h4>${feats}` : ''}
            ${dist.length ? `<h4 style="margin:18px 0 4px;">${t('analytics.trainingData')}</h4>
              <div class="text-dim" style="font-size:12px;margin-bottom:6px;">${t('analytics.trainingData.note')}</div>
              ${bars(dist, v => fmtNumber(v))}` : ''}
          </div>
        </div>`;
    } catch (err) {
      body.innerHTML = '';
      errorState(body, err, loadModelDetails);
    }
  }
});
