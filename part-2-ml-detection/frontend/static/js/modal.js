/**
 * Lightweight modal system: a confirmation dialog (Promise<boolean>)
 * and a generic content modal for detail views (alert details, create
 * user, etc). Both build/destroy their DOM on demand rather than
 * keeping a hidden modal in every page's markup.
 */
function _buildOverlay(innerHtml, { large = false } = {}){
  const overlay = document.createElement('div');
  overlay.className = 'modal-overlay';
  overlay.innerHTML = `<div class="modal ${large ? 'modal-lg' : ''}">${innerHtml}</div>`;
  document.body.appendChild(overlay);
  requestAnimationFrame(() => overlay.classList.add('open'));
  return overlay;
}

function _closeOverlay(overlay){
  overlay.classList.remove('open');
  setTimeout(() => overlay.remove(), 180);
}

/**
 * confirmModal({ title, body, confirmLabel, danger }) -> Promise<boolean>
 * Used for destructive/state-changing actions (disable user, mark alert
 * read, logout) instead of window.confirm().
 */
function confirmModal({ title, body, confirmLabel, cancelLabel, danger = false } = {}){
  return new Promise(resolve => {
    const html = `
      <div class="modal-head"><h3>${title || t('common.confirm')}</h3>
        <button class="modal-close" data-close>${icon('x')}</button>
      </div>
      <p class="text-dim" style="font-size:13.5px; line-height:1.5;">${body || ''}</p>
      <div class="modal-foot">
        <button class="btn btn-secondary" data-cancel>${cancelLabel || t('common.cancel')}</button>
        <button class="btn ${danger ? 'btn-danger' : 'btn-primary'}" data-confirm>${confirmLabel || t('common.confirm')}</button>
      </div>`;
    const overlay = _buildOverlay(html);
    const finish = (result) => { _closeOverlay(overlay); resolve(result); };
    overlay.querySelector('[data-confirm]').addEventListener('click', () => finish(true));
    overlay.querySelector('[data-cancel]').addEventListener('click', () => finish(false));
    overlay.querySelector('[data-close]').addEventListener('click', () => finish(false));
    overlay.addEventListener('click', (e) => { if (e.target === overlay) finish(false); });
    document.addEventListener('keydown', function esc(e){
      if (e.key === 'Escape'){ finish(false); document.removeEventListener('keydown', esc); }
    });
  });
}

/** openModal(title, bodyHtml, { large, footHtml }) -> the overlay element (call closeModal(overlay) to dismiss). */
function openModal(title, bodyHtml, { large = false, footHtml = '' } = {}){
  const html = `
    <div class="modal-head"><h3>${title}</h3>
      <button class="modal-close" data-close>${icon('x')}</button>
    </div>
    <div class="modal-body">${bodyHtml}</div>
    ${footHtml ? `<div class="modal-foot">${footHtml}</div>` : ''}`;
  const overlay = _buildOverlay(html, { large });
  overlay.querySelector('[data-close]').addEventListener('click', () => _closeOverlay(overlay));
  overlay.addEventListener('click', (e) => { if (e.target === overlay) _closeOverlay(overlay); });
  return overlay;
}

function closeModal(overlay){
  if (overlay) _closeOverlay(overlay);
}
