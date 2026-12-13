document.addEventListener('app:shell-ready', async function () {
  let featureRowId = 0;
  let currentPage = 1;
  let examples = [];
  let loadedExample = null;   // { label } while the form still holds an untouched example

  document.getElementById('add-feature-icon').innerHTML = icon('plus');

  await checkModelAvailability();
  await loadExamples();
  addFeatureRow();
  addFeatureRow();
  await loadDetections(1);

  document.getElementById('add-feature-btn').addEventListener('click', () => addFeatureRow());
  document.getElementById('predict-form').addEventListener('submit', onSubmitPredict);
  document.getElementById('example-load-btn').addEventListener('click', onLoadExample);
  document.getElementById('feature-rows').addEventListener('input', () => {
    loadedExample = null;
    document.getElementById('example-status').textContent = '';
  });
  document.addEventListener('i18n:applied', () => {
    document.getElementById('add-feature-icon').innerHTML = icon('plus');
  });

  async function loadExamples() {
    const box = document.getElementById('example-box');
    try {
      const data = await Api.detectionExamples();
      examples = data.items || [];
    } catch (err) {
      examples = [];
    }
    if (!examples.length) { box.classList.add('hidden'); return; }
    const select = document.getElementById('example-select');
    examples.forEach((ex, i) => {
      const opt = document.createElement('option');
      opt.value = String(i);
      opt.textContent = `${ex.label}  (#${i + 1})`;
      select.appendChild(opt);
    });
  }

  function onLoadExample() {
    const idx = document.getElementById('example-select').value;
    if (idx === '') return;
    const ex = examples[Number(idx)];
    document.getElementById('feature-rows').innerHTML = '';
    Object.entries(ex.features).forEach(([name, value]) => addFeatureRow(name, String(value)));
    if (ex.features['Destination Port'] !== undefined) {
      document.getElementById('f-dest-port').value = ex.features['Destination Port'];
    }
    loadedExample = { label: ex.label };
    document.getElementById('example-status').textContent = `${t('detection.example.loaded')} — ${t('detection.example.truth')}: ${ex.label}`;
  }

  async function checkModelAvailability() {
    const banner = document.getElementById('model-unavailable-banner');
    try {
      const status = await Api.systemStatus();
      if (status.ml_model !== 'loaded') {
        banner.innerHTML = `
          <div class="banner banner-warning">
            ${icon('alertTriangle')}
            <div>
              <div style="font-weight:700;margin-bottom:2px;">${t('detection.modelUnavailable.title')}</div>
              <div>${t('detection.modelUnavailable.body')}</div>
            </div>
          </div>`;
        document.getElementById('predict-submit').disabled = true;
      }
    } catch (err) {
      // Non-fatal - the predict call itself will surface a clear error if the model truly isn't available.
    }
  }

  function addFeatureRow(name = '', value = '') {
    const id = `feat-${featureRowId++}`;
    const container = document.getElementById('feature-rows');
    const row = document.createElement('div');
    row.className = 'flex gap-2 mb-2';
    row.id = id;
    row.innerHTML = `
      <input class="input" data-role="fname" data-i18n-placeholder="detection.form.featureName" value="${escapeHtml(name)}">
      <input class="input" data-role="fvalue" data-i18n-placeholder="detection.form.featureValue" value="${escapeHtml(value)}">
      <button type="button" class="btn btn-ghost btn-sm" data-remove>${icon('x')}</button>
    `;
    container.appendChild(row);
    row.querySelector('[data-remove]').addEventListener('click', () => row.remove());
    applyTranslations();
  }

  function collectFeatures() {
    const features = {};
    document.querySelectorAll('#feature-rows > div').forEach(row => {
      const name = row.querySelector('[data-role="fname"]').value.trim();
      const rawValue = row.querySelector('[data-role="fvalue"]').value.trim();
      if (!name) return;
      const numeric = Number(rawValue);
      features[name] = rawValue !== '' && !isNaN(numeric) ? numeric : rawValue;
    });
    return features;
  }

  async function onSubmitPredict(e) {
    e.preventDefault();
    const submitBtn = document.getElementById('predict-submit');
    const features = collectFeatures();

    if (Object.keys(features).length === 0) {
      showToast(t('common.error.generic'), 'error');
      return;
    }

    const payload = { features };
    const sourceIp = document.getElementById('f-source-ip').value.trim();
    const destIp = document.getElementById('f-dest-ip').value.trim();
    const protocol = document.getElementById('f-protocol').value.trim();
    const sourcePort = document.getElementById('f-source-port').value;
    const destPort = document.getElementById('f-dest-port').value;
    if (sourceIp) payload.source_ip = sourceIp;
    if (destIp) payload.destination_ip = destIp;
    if (protocol) payload.protocol = protocol;
    if (sourcePort) payload.source_port = Number(sourcePort);
    if (destPort) payload.destination_port = Number(destPort);

    submitBtn.disabled = true;
    submitBtn.innerHTML = `<span>${t('detection.form.submitting')}</span>`;

    try {
      const result = await Api.predict(payload);
      renderResult(result);
      await loadDetections(1);
    } catch (err) {
      showApiError(err);
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = `<span>${t('detection.form.submit')}</span>`;
    }
  }

  function renderResult(result) {
    const panel = document.getElementById('result-panel');
    const d = result.detection;
    const isAttack = d.prediction === 'ATTACK';
    const alertObj = result.alert || d.alert || null;   // the API returns the alert next to (not inside) the detection
    const severity = alertObj ? alertObj.severity : null;

    panel.innerHTML = `
      <div class="flex items-center gap-3 mb-4">
        <div class="kpi-icon ${isAttack ? 'crit' : ''}" style="width:52px;height:52px;">${icon(isAttack ? 'alertTriangle' : 'checkCircle')}</div>
        <div>
          <div style="font-size:19px;font-weight:700;font-family:var(--font-display);">${isAttack ? t('detection.result.attack') : t('detection.result.benign')}</div>
          <div class="text-dim" style="font-size:12.5px;">${result.model_name || ''}</div>
        </div>
      </div>
      <div class="kv-list mb-3">
        <div class="kv-row"><span class="kv-key">${t('detection.result.prediction')}</span><span class="kv-val">${predictionBadge(d.prediction)}</span></div>
        <div class="kv-row"><span class="kv-key">${t('detection.result.confidence')}</span><span class="kv-val mono">${fmtPercent(d.confidence)}</span></div>
        ${severity ? `<div class="kv-row"><span class="kv-key">${t('common.severity')}</span><span class="kv-val"><span class="badge ${severityBadgeClass(severity)}">${t(severityLabelKey(severity), severity)}</span></span></div>` : ''}
      </div>
      ${loadedExample ? `<div class="kv-row mb-3"><span class="kv-key">${t('detection.example.truth')}</span><span class="kv-val mono">${escapeHtml(loadedExample.label)}</span></div>` : ''}
      ${!alertObj ? `<div class="banner banner-neutral">${icon('info')}<span>${t('detection.result.noAlert')}</span></div>` : ''}
    `;

    const explainCard = document.getElementById('explain-card');
    explainCard.classList.remove('hidden');
    const explanation = Array.isArray(result.explanation) ? result.explanation : [];
    if (!explanation.length) {
      document.getElementById('explain-kv').innerHTML = `
        <div class="text-dim" style="font-size:13px;">${t('detection.explain.unavailable')}</div>`;
      return;
    }
    document.getElementById('explain-kv').innerHTML = explanation.map(item => `
      <div class="kv-row">
        <span class="kv-key mono">${escapeHtml(item.feature)}</span>
        <span class="kv-val mono">${escapeHtml(String(item.value ?? '—'))} <span class="text-dim">(${t('detection.explain.importance')}: ${(item.importance * 100).toFixed(1)}%)</span></span>
      </div>
    `).join('');
  }

  async function loadDetections(page) {
    currentPage = page;
    const body = document.getElementById('detections-body');
    skeletonRows(body, 5, 6);
    try {
      const result = await Api.listDetections({ page, per_page: 10 });
      if (!result.items.length) {
        body.innerHTML = `<tr><td colspan="6"><div class="state-box" style="padding:24px;">${icon('inbox')}<div class="state-body">${t('detection.empty')}</div></div></td></tr>`;
      } else {
        body.innerHTML = result.items.map(d => `
          <tr>
            <td>${predictionBadge(d.prediction)}</td>
            <td class="cell-mono">${fmtPercent(d.confidence)}</td>
            <td class="cell-mono">${escapeHtml(d.source_ip || '—')}${d.source_port ? ':' + d.source_port : ''}</td>
            <td class="cell-mono">${escapeHtml(d.destination_ip || '—')}${d.destination_port ? ':' + d.destination_port : ''}</td>
            <td class="cell-dim">${escapeHtml(d.protocol || '—')}</td>
            <td class="cell-mono">${fmtDateTime(d.timestamp)}</td>
          </tr>`).join('');
      }
      renderPagination(document.getElementById('detections-pagination'), result, loadDetections);
    } catch (err) {
      body.innerHTML = '';
      errorState(body, err, () => loadDetections(currentPage));
    }
  }
});
