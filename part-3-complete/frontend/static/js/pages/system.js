document.addEventListener('app:shell-ready', async function () {
  // helpers first: they are used by the loaders below
  const kv = (key, value) =>
    `<div class="kv-row"><span class="kv-key">${key}</span><span class="kv-val mono">${value}</span></div>`;
  const yesNo = (v) => v === null || v === undefined ? '—' : (v ? t('system.dataset.yes') : t('system.dataset.no'));

  document.getElementById('dataset-recheck').addEventListener('click', loadDataset);
  await Promise.all([loadStatus(), loadModel(), loadDataset()]);
  document.addEventListener('i18n:applied', () => { loadStatus(); loadModel(); loadDataset(); });

  async function loadStatus() {
    const ids = ['status-api', 'status-db', 'status-ml', 'status-dataset', 'status-smtp'];
    const els = ids.map(id => document.getElementById(id));
    els.forEach(el => { el.innerHTML = `<div class="skeleton skeleton-line" style="width:60%"></div>`; });
    try {
      const status = await Api.systemStatus();
      const [apiEl, dbEl, mlEl, dsEl, smtpEl] = els;
      apiEl.innerHTML = statusBlock('ok', t('system.status.running'));
      dbEl.innerHTML = status.database === 'connected'
        ? statusBlock('ok', t('system.status.connected')) : statusBlock('bad', t('system.status.notInitialized'));
      mlEl.innerHTML = status.ml_model === 'loaded'
        ? statusBlock('ok', t('system.status.loaded')) : statusBlock('warn', t('system.status.notTrained'));
      const ds = { ready: ['ok', 'system.status.ready'], incomplete: ['warn', 'system.status.incomplete'] }[status.dataset] || ['bad', 'system.status.missing'];
      dsEl.innerHTML = statusBlock(ds[0], t(ds[1]));
      smtpEl.innerHTML = status.smtp === 'configured'
        ? statusBlock('ok', t('system.status.configured')) : statusBlock('warn', t('system.status.notConfigured'));
    } catch (err) {
      els.forEach(el => errorState(el, err, loadStatus));
    }
  }

  function statusBlock(kind, label) {
    const dot = kind === 'ok' ? 'running' : 'stopped';
    const badge = kind === 'ok' ? 'badge-success' : (kind === 'warn' ? 'badge-medium' : 'badge-critical');
    return `<div class="flex items-center gap-2"><span class="sim-status-dot ${dot}"></span><span class="badge ${badge}">${label}</span></div>`;
  }

  async function loadModel() {
    const body = document.getElementById('model-body');
    body.innerHTML = `<div class="skeleton skeleton-line" style="width:60%"></div>`;
    try {
      const m = await Api.modelInfo();
      if (!m.available) { body.innerHTML = ''; emptyState(body, { titleKey: 'system.model.none', iconName: 'cpu' }); return; }
      const pct = (v) => fmtPercent(v);
      body.innerHTML = `
        <div class="grid grid-2">
          <div class="kv-list">
            ${kv(t('system.model.name'), escapeHtml(m.model_name || '—'))}
            ${kv(t('system.model.version'), escapeHtml(m.version || '—'))}
            ${kv(t('system.model.type'), escapeHtml(m.model_type || '—'))}
            ${kv(t('system.model.trainedAt'), fmtDateTime(m.trained_at))}
            ${kv(t('system.model.dataset'), escapeHtml(m.dataset_source || '—'))}
            ${kv(t('system.model.files'), fmtNumber(m.dataset_files_used))}
            ${kv(t('system.model.rows'), fmtNumber(m.rows_after_cleaning))}
            ${kv(t('system.model.split'), `${fmtNumber(m.train_size)} / ${fmtNumber(m.test_size)}`)}
            ${kv(t('system.model.features'), fmtNumber(m.feature_count))}
            ${kv(t('system.model.classWeight'), escapeHtml(String(m.class_weight)))}
          </div>
          <div class="grid grid-2" style="align-content:start;">
            <div class="kpi-card"><div class="kpi-value">${pct(m.metrics.accuracy)}</div><div class="kpi-label" data-i18n="analytics.metric.accuracy"></div></div>
            <div class="kpi-card"><div class="kpi-value">${pct(m.metrics.precision)}</div><div class="kpi-label" data-i18n="analytics.metric.precision"></div></div>
            <div class="kpi-card"><div class="kpi-value">${pct(m.metrics.recall)}</div><div class="kpi-label" data-i18n="analytics.metric.recall"></div></div>
            <div class="kpi-card"><div class="kpi-value">${pct(m.metrics.f1)}</div><div class="kpi-label" data-i18n="analytics.metric.f1"></div></div>
          </div>
        </div>`;
      applyTranslations();
    } catch (err) {
      body.innerHTML = '';
      errorState(body, err, loadModel);
    }
  }

  async function loadDataset() {
    const body = document.getElementById('dataset-body');
    body.innerHTML = `<div class="skeleton skeleton-line" style="width:60%"></div>`;
    try {
      const d = await Api.datasetStatus();
      if (d.status === 'missing') {
        body.innerHTML = '';
        emptyState(body, { titleKey: 'system.dataset.notFound', iconName: 'inbox' });
        return;
      }
      const kind = d.status === 'ready' ? 'ok' : (d.status === 'incomplete' ? 'warn' : 'bad');
      const statusKey = { ready: 'system.status.ready', incomplete: 'system.status.incomplete', invalid: 'system.status.invalid' }[d.status] || 'system.status.invalid';
      const problems = (d.errors || []).map(e => `<li>${escapeHtml(e)}</li>`).join('');
      const missing = (d.missing_files || []).map(f => `<li class="mono">${escapeHtml(f)}</li>`).join('');
      body.innerHTML = `
        <div class="mb-3">${statusBlock(kind, t(statusKey))}</div>
        <div class="kv-list">
          ${kv(t('system.dataset.files'), `${d.files_found} / ${d.files_expected}`)}
          ${kv(t('system.dataset.rows'), fmtNumber(d.rows))}
          ${kv(t('system.dataset.features'), fmtNumber(d.features))}
          ${kv(t('system.dataset.label'), yesNo(d.label_column_present))}
          ${kv(t('system.dataset.consistent'), yesNo(d.columns_consistent))}
          ${kv(t('system.dataset.matchesModel'), yesNo(d.matches_model))}
          ${kv(t('system.dataset.badValues'), fmtNumber(d.missing_or_infinite_in_sample))}
        </div>
        <div class="text-dim" style="font-size:12.5px;margin-top:8px;">${t('system.dataset.note').replace('{n}', fmtNumber(d.sample_rows_per_file))}</div>
        ${missing ? `<div style="margin-top:12px;"><b>${t('system.dataset.missingFiles')}</b><ul>${missing}</ul></div>` : ''}
        ${problems ? `<div class="banner banner-critical" style="margin-top:12px;"><div><b>${t('system.dataset.problems')}</b><ul>${problems}</ul></div></div>` : ''}`;
    } catch (err) {
      body.innerHTML = '';
      errorState(body, err, loadDataset);
    }
  }
});
