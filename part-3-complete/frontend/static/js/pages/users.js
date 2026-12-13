document.addEventListener('app:shell-ready', async function () {
  document.getElementById('create-user-icon').innerHTML = icon('plus');
  let currentPage = 1;

  await loadUsers(1);

  document.getElementById('create-user-btn').addEventListener('click', openCreateModal);

  async function loadUsers(page) {
    currentPage = page;
    const body = document.getElementById('users-body');
    skeletonRows(body, 6, 6);
    try {
      const result = await Api.listUsers({ page, per_page: 20 });
      renderRows(result.items);
      renderPagination(document.getElementById('users-pagination'), result, loadUsers);
    } catch (err) {
      body.innerHTML = '';
      if (err instanceof ApiError && err.status === 403) {
        document.getElementById('users-card').classList.add('hidden');
        document.getElementById('users-forbidden').classList.remove('hidden');
      } else {
        errorState(body, err, () => loadUsers(currentPage));
      }
    }
  }

  function renderRows(items) {
    const body = document.getElementById('users-body');
    if (!items.length) {
      body.innerHTML = `<tr><td colspan="6"><div class="state-box" style="padding:24px;">${icon('inbox')}<div class="state-body">${t('users.empty')}</div></div></td></tr>`;
      return;
    }
    const me = getCachedUser();
    body.innerHTML = items.map(u => `
      <tr>
        <td>${escapeHtml(u.name)}</td>
        <td class="cell-mono">${escapeHtml(u.email)}</td>
        <td><span class="badge badge-neutral">${t('users.role.' + u.role, u.role)}</span></td>
        <td><span class="badge ${u.is_active ? 'badge-success' : 'badge-critical'}">${u.is_active ? t('users.status.active') : t('users.status.disabled')}</span></td>
        <td class="cell-mono">${fmtDateTime(u.created_at)}</td>
        <td>
          <div class="flex gap-2">
            <button class="btn btn-secondary btn-sm" data-edit="${u.id}">${t('users.action.edit')}</button>
            ${u.id !== me?.id ? `<button class="btn ${u.is_active ? 'btn-danger' : 'btn-secondary'} btn-sm" data-toggle="${u.id}" data-active="${u.is_active}">${u.is_active ? t('users.action.disable') : t('users.action.enable')}</button>` : ''}
          </div>
        </td>
      </tr>`).join('');

    body.querySelectorAll('[data-edit]').forEach(btn => btn.addEventListener('click', () => openEditModal(items.find(u => u.id === Number(btn.dataset.edit)))));
    body.querySelectorAll('[data-toggle]').forEach(btn => btn.addEventListener('click', () => toggleUser(btn.dataset.toggle, btn.dataset.active === 'true')));
  }

  async function toggleUser(id, isActive) {
    const ok = await confirmModal({
      title: isActive ? t('users.action.disable') : t('users.action.enable'),
      body: currentLang() === 'ar' ? 'هل أنت متأكد؟' : 'Are you sure?',
      danger: isActive,
    });
    if (!ok) return;
    try {
      if (isActive) await Api.disableUser(id); else await Api.enableUser(id);
      showToast(t('toast.userUpdated'), 'success');
      loadUsers(currentPage);
    } catch (err) {
      showApiError(err);
    }
  }

  function openCreateModal() {
    const body = `
      <form id="create-user-form">
        <div class="field"><label data-i18n="common.name"></label><input class="input" id="cu-name" required></div>
        <div class="field"><label data-i18n="common.email"></label><input class="input" type="email" id="cu-email" required></div>
        <div class="field"><label data-i18n="users.create.password"></label><input class="input" type="password" id="cu-password" minlength="8" required></div>
        <div class="field">
          <label data-i18n="common.role"></label>
          <select class="input" id="cu-role">
            <option value="analyst" data-i18n="users.role.analyst"></option>
            <option value="admin" data-i18n="users.role.admin"></option>
          </select>
        </div>
      </form>`;
    const footHtml = `
      <button class="btn btn-secondary" data-close data-i18n="common.cancel"></button>
      <button class="btn btn-primary" id="submit-create-user" data-i18n="common.save"></button>`;
    const overlay = openModal(t('users.create.title'), body, { footHtml });
    applyTranslations();
    overlay.querySelector('#submit-create-user').addEventListener('click', async () => {
      const name = overlay.querySelector('#cu-name').value.trim();
      const email = overlay.querySelector('#cu-email').value.trim();
      const password = overlay.querySelector('#cu-password').value;
      const role = overlay.querySelector('#cu-role').value;
      if (!name || !email || !password) { showToast(t('common.error.generic'), 'error'); return; }
      try {
        await Api.createUser({ name, email, password, role });
        showToast(t('toast.userCreated'), 'success');
        closeModal(overlay);
        loadUsers(1);
      } catch (err) {
        showApiError(err);
      }
    });
  }

  function openEditModal(user) {
    const body = `
      <div class="field"><label data-i18n="common.name"></label><input class="input" id="eu-name" value="${escapeHtml(user.name)}"></div>
      <div class="field">
        <label data-i18n="common.role"></label>
        <select class="input" id="eu-role">
          <option value="analyst" ${user.role === 'analyst' ? 'selected' : ''} data-i18n="users.role.analyst"></option>
          <option value="admin" ${user.role === 'admin' ? 'selected' : ''} data-i18n="users.role.admin"></option>
        </select>
      </div>`;
    const footHtml = `
      <button class="btn btn-secondary" data-close data-i18n="common.cancel"></button>
      <button class="btn btn-primary" id="submit-edit-user" data-i18n="common.save"></button>`;
    const overlay = openModal(`${t('users.action.edit')} — ${escapeHtml(user.name)}`, body, { footHtml });
    applyTranslations();
    overlay.querySelector('#submit-edit-user').addEventListener('click', async () => {
      const name = overlay.querySelector('#eu-name').value.trim();
      const role = overlay.querySelector('#eu-role').value;
      try {
        await Api.updateUser(user.id, { name, role });
        showToast(t('toast.userUpdated'), 'success');
        closeModal(overlay);
        loadUsers(currentPage);
      } catch (err) {
        showApiError(err);
      }
    });
  }
});
