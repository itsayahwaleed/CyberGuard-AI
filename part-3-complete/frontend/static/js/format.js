/**
 * Small formatting helpers shared across pages.
 */
function fmtDateTime(iso){
  if (!iso) return '—';
  const d = new Date(iso);
  if (isNaN(d.getTime())) return String(iso);
  return d.toLocaleString(currentLang() === 'ar' ? 'ar-EG' : 'en-US', {
    year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
  });
}

function fmtPercent(value, digits = 1){
  if (value === null || value === undefined) return '—';
  return `${(value * 100).toFixed(digits)}%`;
}

function fmtNumber(value){
  if (value === null || value === undefined) return '—';
  return Number(value).toLocaleString(currentLang() === 'ar' ? 'ar-EG' : 'en-US');
}

function severityBadgeClass(severity){
  const map = { Critical: 'badge-critical', High: 'badge-high', Medium: 'badge-medium', Low: 'badge-low' };
  return map[severity] || 'badge-neutral';
}

function severityLabelKey(severity){
  const map = { Critical: 'alerts.severity.critical', High: 'alerts.severity.high', Medium: 'alerts.severity.medium', Low: 'alerts.severity.low' };
  return map[severity] || null;
}

function statusBadgeClass(status){
  const map = {
    new: 'badge-critical',
    read: 'badge-medium',
    acknowledged: 'badge-medium',
    investigating: 'badge-high',
    resolved: 'badge-success',
  };
  return map[status] || 'badge-neutral';
}

function predictionBadge(prediction){
  return prediction === 'ATTACK'
    ? `<span class="badge badge-critical">${t('detection.result.attack', 'Attack')}</span>`
    : `<span class="badge badge-success">${t('detection.result.benign', 'Benign')}</span>`;
}

function escapeHtml(str){
  if (str === null || str === undefined) return '';
  return String(str)
    .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;').replaceAll("'", '&#39;');
}

/**
 * Renders a standard pagination footer into `container` given a
 * {page, per_page, total} envelope, and calls `onChange(newPage)` when
 * the user moves.
 */
function renderPagination(container, { page, per_page, total }, onChange){
  const totalPages = Math.max(1, Math.ceil(total / per_page));
  container.innerHTML = `
    <div class="pagination-info">${t('common.page')} ${page} ${t('common.of')} ${totalPages} · ${fmtNumber(total)} ${t('common.total') || ''}</div>
    <div class="pagination-controls">
      <button class="btn btn-secondary btn-sm" data-prev ${page <= 1 ? 'disabled' : ''}>${t('common.previous')}</button>
      <button class="btn btn-secondary btn-sm" data-next ${page >= totalPages ? 'disabled' : ''}>${t('common.next')}</button>
    </div>`;
  const prevBtn = container.querySelector('[data-prev]');
  const nextBtn = container.querySelector('[data-next]');
  if (prevBtn) prevBtn.addEventListener('click', () => onChange(page - 1));
  if (nextBtn) nextBtn.addEventListener('click', () => onChange(page + 1));
}

function skeletonRows(container, rows = 5, cols = 4){
  container.innerHTML = Array.from({ length: rows }).map(() => `
    <tr>${Array.from({ length: cols }).map(() => `<td><div class="skeleton skeleton-line" style="width:${60 + Math.random()*30}%"></div></td>`).join('')}</tr>
  `).join('');
}

function emptyState(container, { titleKey, bodyKey, iconName = 'inbox', retry = null }){
  container.innerHTML = `
    <div class="state-box">
      ${icon(iconName)}
      <div class="state-title">${t(titleKey)}</div>
      ${bodyKey ? `<div class="state-body">${t(bodyKey)}</div>` : ''}
      ${retry ? `<button class="btn btn-secondary btn-sm mt-3" data-retry>${icon('refresh')} ${t('common.retry')}</button>` : ''}
    </div>`;
  if (retry) container.querySelector('[data-retry]').addEventListener('click', retry);
}

function errorState(container, err, retry){
  const message = err instanceof ApiError ? err.message : t('common.error.generic');
  container.innerHTML = `
    <div class="state-box">
      ${icon('alertTriangle')}
      <div class="state-title">${t('common.error.generic')}</div>
      <div class="state-body">${escapeHtml(message)}</div>
      ${retry ? `<button class="btn btn-secondary btn-sm mt-3" data-retry>${icon('refresh')} ${t('common.retry')}</button>` : ''}
    </div>`;
  if (retry) container.querySelector('[data-retry]').addEventListener('click', retry);
}
