/**
 * Thin Chart.js wrappers so every page configures charts the same way
 * (grid/text colors follow the active theme, tooltips match the design
 * system). Chart.js is loaded from cdnjs in each page that needs it.
 */
function lineChartConfig(labels, data, label){
  const c = chartThemeColors();
  return {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label,
        data,
        borderColor: c.brand,
        backgroundColor: 'rgba(43,212,163,0.12)',
        tension: 0.35,
        fill: true,
        pointRadius: 2,
        pointBackgroundColor: c.brand,
        borderWidth: 2
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { color: c.grid }, ticks: { color: c.text, font: { size: 11 } } },
        y: { grid: { color: c.grid }, ticks: { color: c.text, font: { size: 11 }, precision: 0 }, beginAtZero: true }
      }
    }
  };
}

function severityDoughnutConfig(severityMap){
  const c = chartThemeColors();
  const colors = { Critical: '#f5455c', High: '#f7943c', Medium: '#eab308', Low: '#4aa8f0' };
  const labels = Object.keys(severityMap);
  return {
    type: 'doughnut',
    data: {
      labels: labels.map(l => t(severityLabelKey(l) || l, l)),
      datasets: [{
        data: labels.map(l => severityMap[l]),
        backgroundColor: labels.map(l => colors[l] || '#8592a8'),
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '68%',
      plugins: { legend: { position: 'bottom', labels: { color: c.text, boxWidth: 10, font: { size: 11 } } } }
    }
  };
}

function attackBenignBarConfig(attacks, benign){
  const c = chartThemeColors();
  return {
    type: 'bar',
    data: {
      labels: [t('detection.result.benign', 'Benign'), t('detection.result.attack', 'Attack')],
      datasets: [{
        data: [benign, attacks],
        backgroundColor: ['#2bd4a3', '#f5455c'],
        borderRadius: 6,
        maxBarThickness: 56
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { display: false }, ticks: { color: c.text, font: { size: 12, weight: '600' } } },
        y: { grid: { color: c.grid }, ticks: { color: c.text, precision: 0 }, beginAtZero: true }
      }
    }
  };
}

/** Destroys an existing Chart instance on a canvas (if any) before creating a new one - avoids leaks on re-render/theme switch. */
function renderChart(canvasEl, config){
  if (typeof Chart === 'undefined'){
    // Chart.js failed to load from the CDN (blocked network, ad-blocker,
    // offline, etc). Surface a clear, specific message instead of letting
    // `new Chart(...)` throw a raw ReferenceError that callers would only
    // ever see as a generic "something went wrong".
    throw new ApiError(t('common.error.chartLibrary', "Couldn't load the charting library. Check your connection and reload."), 0, null);
  }
  if (canvasEl._chartInstance) canvasEl._chartInstance.destroy();
  canvasEl._chartInstance = new Chart(canvasEl.getContext('2d'), config);
  return canvasEl._chartInstance;
}
