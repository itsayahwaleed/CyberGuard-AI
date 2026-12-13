/**
 * API client for the CyberGuard AI backend.
 *
 * Every path here corresponds to an actual blueprint route in
 * backend/routes/*.py (reviewed before writing this file). Nothing here
 * calls an endpoint that doesn't exist on the backend.
 *
 * The backend is served from the same Flask app/origin as this frontend
 * (see app.py), so requests are same-origin and relative - no CORS
 * configuration or base-URL setting is needed to run this locally.
 *
 * Response envelope (backend/utils/responses.py):
 *   success: { success: true, data?: ..., message?: ... }
 *   error:   { success: false, message: ..., errors?: {...} }
 */
const API_BASE = '/api';
const TOKEN_STORAGE_KEY = 'cg_token';
const USER_STORAGE_KEY = 'cg_user';

class ApiError extends Error {
  constructor(message, status, errors){
    super(message);
    this.status = status;
    this.errors = errors || null;
  }
}

function getToken(){
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

function setSession(token, user){
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
  localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
}

function getCachedUser(){
  try {
    return JSON.parse(localStorage.getItem(USER_STORAGE_KEY) || 'null');
  } catch { return null; }
}

function clearSession(){
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  localStorage.removeItem(USER_STORAGE_KEY);
}

/**
 * Core request helper. Resolves with the `data` field of a successful
 * response envelope. Throws ApiError (status + optional field errors)
 * on any failure, including network failures, so every caller can use
 * one try/catch shape.
 */
async function apiFetch(path, { method = 'GET', body, params, auth = true } = {}){
  let url = `${API_BASE}${path}`;
  if (params){
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '')
    ).toString();
    if (qs) url += `?${qs}`;
  }

  const headers = { 'Content-Type': 'application/json' };
  if (auth){
    const token = getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;
  }

  let res;
  try {
    res = await fetch(url, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined
    });
  } catch (networkErr){
    throw new ApiError(t('common.error.network', "Can't reach the server."), 0, null);
  }

  let payload = null;
  try { payload = await res.json(); } catch { /* empty body, e.g. some 204s */ }

  if (res.status === 401){
    clearSession();
    if (!location.pathname.endsWith('/login.html') && location.pathname !== '/'){
      const next = encodeURIComponent(location.pathname + location.search);
      location.href = `/login.html?next=${next}&reason=expired`;
    }
  }

  if (!res.ok || !payload || payload.success === false){
    const message = (payload && payload.message) || `Request failed (${res.status}).`;
    throw new ApiError(message, res.status, payload ? payload.errors : null);
  }

  return payload.data;
}

const Api = {
  // ---- auth ----
  login: (email, password) => apiFetch('/auth/login', { method: 'POST', body: { email, password }, auth: false }),
  logout: () => apiFetch('/auth/logout', { method: 'POST' }),
  me: () => apiFetch('/auth/me'),

  // ---- system ----
  health: () => apiFetch('/system/health', { auth: false }),
  systemStatus: () => apiFetch('/system/status', { auth: false }),
  dashboardSummary: (params) => apiFetch('/dashboard/summary', { params }),
  dashboardCharts: (params) => apiFetch('/dashboard/charts', { params }),
  modelInfo: () => apiFetch('/system/model'),
  datasetStatus: () => apiFetch('/system/dataset'),
  emailStatus: () => apiFetch('/system/email'),
  emailTest: () => apiFetch('/system/email/test', { method: 'POST' }),
  emailDigest: () => apiFetch('/system/email/digest', { method: 'POST' }),
  analyticsAttacks: () => apiFetch('/analytics/attacks'),
  analyticsTraffic: () => apiFetch('/analytics/traffic'),
  analyticsModelPerformance: () => apiFetch('/analytics/model-performance'),
  simStart: () => apiFetch('/simulation/start', { method: 'POST' }),
  simPause: () => apiFetch('/simulation/pause', { method: 'POST' }),
  simStop: () => apiFetch('/simulation/stop', { method: 'POST' }),
  simReset: () => apiFetch('/simulation/reset', { method: 'POST' }),
  simStatus: () => apiFetch('/simulation/status'),
  getSettings: () => apiFetch('/system/settings'),
  updateSettings: (data) => apiFetch('/system/settings', { method: 'PATCH', body: data }),

  // ---- detection ----
  predict: (payload) => apiFetch('/detection/predict', { method: 'POST', body: payload }),
  detectionExamples: () => apiFetch('/detection/examples'),
  listDetections: (params) => apiFetch('/detection', { params }),
  getDetection: (id) => apiFetch(`/detection/${id}`),

  // ---- alerts ----
  listAlerts: (params) => apiFetch('/alerts', { params }),
  getAlert: (id) => apiFetch(`/alerts/${id}`),
  markAlertRead: (id) => apiFetch(`/alerts/${id}/read`, { method: 'PATCH' }),
  acknowledgeAlert: (id) => apiFetch(`/alerts/${id}/acknowledge`, { method: 'PATCH' }),
  investigateAlert: (id) => apiFetch(`/alerts/${id}/investigate`, { method: 'PATCH' }),
  resolveAlert: (id) => apiFetch(`/alerts/${id}/resolve`, { method: 'PATCH' }),

  // ---- analytics / dashboard ----

  // ---- logs ----
  listActivityLogs: (params) => apiFetch('/logs/activity', { params }),

  // ---- simulation ----

  // ---- users (admin only) ----
  listUsers: (params) => apiFetch('/users', { params }),
  createUser: (data) => apiFetch('/users', { method: 'POST', body: data }),
  updateUser: (id, data) => apiFetch(`/users/${id}`, { method: 'PATCH', body: data }),
  disableUser: (id) => apiFetch(`/users/${id}/disable`, { method: 'PATCH' }),
  enableUser: (id) => apiFetch(`/users/${id}/enable`, { method: 'PATCH' })
};
