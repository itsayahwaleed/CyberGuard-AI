/**
 * Toast notifications. Injects a single stack container into <body> on
 * first use. `type` is 'success' | 'error' | 'warning' | 'info'.
 */
function _toastStack(){
  let stack = document.querySelector('.toast-stack');
  if (!stack){
    stack = document.createElement('div');
    stack.className = 'toast-stack';
    document.body.appendChild(stack);
  }
  return stack;
}

/**
 * Local-only display preference (Settings > Notifications). Purely a
 * frontend UX toggle - not backed by any API, since the backend has no
 * notification-preferences endpoint. Errors always show regardless of
 * this preference, since silently swallowing a failed action would be
 * misleading.
 */
function _toastsEnabled(){
  return localStorage.getItem('cg_toast_enabled') !== '0';
}

function showToast(message, type = 'info', duration = 4200){
  if (type !== 'error' && !_toastsEnabled()) return;
  const stack = _toastStack();
  const el = document.createElement('div');
  el.className = `toast toast-${type}`;
  const iconName = { success: 'checkCircle', error: 'alertCircle', warning: 'alertTriangle', info: 'info' }[type] || 'info';
  el.innerHTML = `${icon(iconName)}<span>${message}</span>`;
  stack.appendChild(el);
  setTimeout(() => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(6px)';
    el.style.transition = 'opacity .18s ease, transform .18s ease';
    setTimeout(() => el.remove(), 200);
  }, duration);
}

/** Convenience for API errors: shows the message, and logs field errors to console for debugging. */
function showApiError(err){
  const message = err instanceof ApiError ? err.message : (t('common.error.generic'));
  showToast(message, 'error');
  if (err && err.errors) console.warn('Field errors:', err.errors);
}
