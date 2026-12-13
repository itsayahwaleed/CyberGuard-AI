document.addEventListener('app:shell-ready', async function () {
  let currentPage = 1;
  let debounceTimer = null;

  document.getElementById('search-icon').innerHTML = icon('search');

  await loadAlerts(1);

  document.getElementById('filter-severity').addEventListener('change', () => loadAlerts(1));
  document.getElementById('filter-status').addEventListener('change', () => loadAlerts(1));
  document.getElementById('alert-search').addEventListener('input', () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => filterVisibleRows(), 250);
  });

  async function loadAlerts(page) {
    currentPage = page;
    const body = document.getElementById('alerts-body');
    skeletonRows(body, 6, 6);
    try {
      const params = {
        page,
        per_page: 20,
        severity: document.getElementById('filter-severity').value || undefined,
        status: document.getElementById('filter-status').value || undefined,
      };
      const result = await Api.listAlerts(params);
      renderRows(result.items);
      renderPagination(document.getElementById('alerts-pagination'), result, loadAlerts);
      filterVisibleRows();
    } catch (err) {
      body.innerHTML = '';
      errorState(body, err, () => loadAlerts(currentPage));
    }
  }

  function renderRows(items) {
    const body = document.getElementById('alerts-body');
    if (!items.length) {
      body.innerHTML = `<tr><td colspan="6"><div class="state-box" style="padding:24px;">${icon('inbox')}<div class="state-body">${t('alerts.empty')}</div></div></td></tr>`;
      return;
    }
    body.innerHTML = items.map(a => `
      <tr class="row-clickable" data-id="${a.id}" data-title="${escapeHtml(a.title).toLowerCase()}">
        <td><span class="badge ${severityBadgeClass(a.severity)}">${t(severityLabelKey(a.severity) || a.severity, a.severity)}</span></td>
        <td class="truncate" style="max-width:280px;">${escapeHtml(a.title)}</td>
        <td class="cell-mono">${escapeHtml(a.detection_display_id || ('#' + a.detection_id))}</td>
        <td><span class="badge ${statusBadgeClass(a.status)}">${t('alerts.status.' + a.status, a.status)}</span></td>
        <td class="cell-mono">${fmtDateTime(a.created_at)}</td>
        <td>${rowActionsHtml(a)}</td>
      </tr>`).join('');

    body.querySelectorAll('[data-ack]').forEach(btn => {
      btn.addEventListener('click', (e) => handleAction(e, btn.dataset.ack, Api.acknowledgeAlert, 'toast.markedRead'));
    });
    body.querySelectorAll('[data-investigate]').forEach(btn => {
      btn.addEventListener('click', (e) => handleAction(e, btn.dataset.investigate, Api.investigateAlert, 'toast.investigating'));
    });
    body.querySelectorAll('[data-resolve]').forEach(btn => {
      btn.addEventListener('click', (e) => handleAction(e, btn.dataset.resolve, Api.resolveAlert, 'toast.resolved'));
    });

    body.querySelectorAll('tr[data-id]').forEach(row => {
      row.addEventListener('click', () => openAlertDetail(row.dataset.id));
    });
  }

  function rowActionsHtml(a){
    if (a.status === 'new') {
      return `<button class="btn btn-secondary btn-sm" data-ack="${a.id}">${t('alerts.acknowledge')}</button>`;
    }
    if (a.status === 'acknowledged') {
      return `<button class="btn btn-secondary btn-sm" data-investigate="${a.id}">${t('alerts.investigate')}</button>`;
    }
    if (a.status === 'investigating') {
      return `<button class="btn btn-primary btn-sm" data-resolve="${a.id}">${t('alerts.resolve')}</button>`;
    }
    return '';
  }

  async function handleAction(e, id, apiCall, toastKey){
    e.stopPropagation();
    try {
      await apiCall(id);
      showToast(t(toastKey), 'success');
      loadAlerts(currentPage);
    } catch (err) {
      showApiError(err);
    }
  }

  function filterVisibleRows() {
    const q = document.getElementById('alert-search').value.trim().toLowerCase();
    document.querySelectorAll('#alerts-body tr[data-id]').forEach(row => {
      row.style.display = !q || row.dataset.title.includes(q) ? '' : 'none';
    });
  }

  async function openAlertDetail(id) {
    try {
      const a = await Api.getAlert(id);
      const detection = await Api.getDetection(a.detection_id).catch(() => null);
      const body = `
        <div class="kv-list">
          <div class="kv-row"><span class="kv-key">${t('alerts.detail.alertId')}</span><span class="kv-val mono">${escapeHtml(a.display_id || ('#' + a.id))}</span></div>
          <div class="kv-row"><span class="kv-key">${t('common.severity')}</span><span class="kv-val"><span class="badge ${severityBadgeClass(a.severity)}">${t(severityLabelKey(a.severity) || a.severity, a.severity)}</span></span></div>
          <div class="kv-row"><span class="kv-key">${t('common.status')}</span><span class="kv-val"><span class="badge ${statusBadgeClass(a.status)}">${t('alerts.status.' + a.status, a.status)}</span></span></div>
          <div class="kv-row"><span class="kv-key">${t('alerts.detail.description')}</span><span class="kv-val" style="text-align:end;max-width:60%;">${escapeHtml(a.description || '—')}</span></div>
          <div class="kv-row"><span class="kv-key">${t('alerts.detail.detectionId')}</span><span class="kv-val mono">${escapeHtml(a.detection_display_id || ('#' + a.detection_id))}</span></div>
          ${detection ? `
          <div class="kv-row"><span class="kv-key">${t('detection.table.source')}</span><span class="kv-val mono">${escapeHtml(detection.source_ip || '—')}${detection.source_port ? ':' + detection.source_port : ''}</span></div>
          <div class="kv-row"><span class="kv-key">${t('detection.table.destination')}</span><span class="kv-val mono">${escapeHtml(detection.destination_ip || '—')}${detection.destination_port ? ':' + detection.destination_port : ''}</span></div>
          <div class="kv-row"><span class="kv-key">${t('detection.result.confidence')}</span><span class="kv-val mono">${fmtPercent(detection.confidence)}</span></div>` : ''}
          <div class="kv-row"><span class="kv-key">${t('common.timestamp')}</span><span class="kv-val mono">${fmtDateTime(a.created_at)}</span></div>
          ${a.resolved_at ? `<div class="kv-row"><span class="kv-key">${t('alerts.detail.resolvedAt')}</span><span class="kv-val mono">${fmtDateTime(a.resolved_at)}</span></div>` : ''}
        </div>`;
      const footHtml = rowActionsHtml(a).replace('btn-sm', '');
      const overlay = openModal(t('alerts.detail.title'), body, { footHtml });
      const ackBtn = overlay.querySelector('[data-ack]');
      const investigateBtn = overlay.querySelector('[data-investigate]');
      const resolveBtn = overlay.querySelector('[data-resolve]');
      [ackBtn, investigateBtn, resolveBtn].filter(Boolean).forEach(btn => {
        btn.addEventListener('click', async () => {
          try {
            let toastKey = 'toast.markedRead';
            if (btn === ackBtn) { await Api.acknowledgeAlert(a.id); toastKey = 'toast.markedRead'; }
            if (btn === investigateBtn) { await Api.investigateAlert(a.id); toastKey = 'toast.investigating'; }
            if (btn === resolveBtn) { await Api.resolveAlert(a.id); toastKey = 'toast.resolved'; }
            showToast(t(toastKey), 'success');
            closeModal(overlay);
            loadAlerts(currentPage);
          } catch (err) {
            showApiError(err);
          }
        });
      });
    } catch (err) {
      showApiError(err);
    }
  }
});
