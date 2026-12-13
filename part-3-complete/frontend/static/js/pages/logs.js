document.addEventListener('app:shell-ready', async function () {
  // Known action values, derived from the actual ActivityLogService.log() call
  // sites across the backend (auth_service, user routes, detection_service,
  // simulation) - not an arbitrary/fabricated list.
  const KNOWN_ACTIONS = [
    'login_success', 'login_failed', 'logout',
    'user_created', 'user_updated', 'user_disabled', 'user_enabled',
    'detection_created', 'alert_created',
  ];

  let currentPage = 1;

  populateActionFilter();
  await loadLogs(1);

  document.getElementById('filter-action').addEventListener('change', () => loadLogs(1));
  document.getElementById('filter-user-id').addEventListener('input', debounce(() => loadLogs(1), 400));

  function populateActionFilter() {
    const select = document.getElementById('filter-action');
    KNOWN_ACTIONS.forEach(action => {
      const opt = document.createElement('option');
      opt.value = action;
      opt.textContent = action.replaceAll('_', ' ');
      select.appendChild(opt);
    });
  }

  function debounce(fn, ms) {
    let timer;
    return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), ms); };
  }

  async function loadLogs(page) {
    currentPage = page;
    const body = document.getElementById('logs-body');
    skeletonRows(body, 8, 5);
    try {
      const userIdValue = document.getElementById('filter-user-id').value;
      const params = {
        page,
        per_page: 20,
        action: document.getElementById('filter-action').value || undefined,
        user_id: userIdValue ? Number(userIdValue) : undefined,
      };
      const result = await Api.listActivityLogs(params);
      if (!result.items.length) {
        body.innerHTML = `<tr><td colspan="5"><div class="state-box" style="padding:24px;">${icon('inbox')}<div class="state-body">${t('logs.empty')}</div></div></td></tr>`;
      } else {
        body.innerHTML = result.items.map(l => `
          <tr>
            <td><span class="badge badge-neutral">${escapeHtml(l.action)}</span></td>
            <td class="truncate" style="max-width:340px;">${escapeHtml(l.description || '—')}</td>
            <td class="cell-mono">${l.user_id !== null ? '#' + l.user_id : `<span class="cell-dim">${t('logs.system')}</span>`}</td>
            <td class="cell-mono">${escapeHtml(l.ip_address || '—')}</td>
            <td class="cell-mono">${fmtDateTime(l.created_at)}</td>
          </tr>`).join('');
      }
      renderPagination(document.getElementById('logs-pagination'), result, loadLogs);
    } catch (err) {
      body.innerHTML = '';
      errorState(body, err, () => loadLogs(currentPage));
    }
  }
});
