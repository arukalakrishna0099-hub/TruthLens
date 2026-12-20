// Thin fetch wrapper. All backend calls go through here.
const BASE = import.meta.env.VITE_API_URL || "";
const TOKEN_KEY = "truthlens_token";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

let onUnauthorized = () => {};
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn; };

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; }
}

async function request(path, { method = "GET", body, params } = {}) {
  const url = new URL(BASE + path, window.location.origin);
  if (params) Object.entries(params).forEach(([k, v]) => v !== "" && v != null && url.searchParams.set(k, v));
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;

  let res;
  try {
    res = await fetch(url, { method, headers, body: body ? JSON.stringify(body) : undefined });
  } catch {
    throw new ApiError("Cannot reach the TruthLens server. Check your connection and try again.", 0);
  }
  if (res.status === 204) return null;
  let data = null;
  try { data = await res.json(); } catch { /* non-JSON body */ }
  if (!res.ok) {
    if (res.status === 401 && token && !path.startsWith("/api/auth/login")) onUnauthorized();
    const detail = typeof data?.detail === "string" ? data.detail
      : Array.isArray(data?.detail) ? data.detail.map((d) => d.msg).join("; ") : `Request failed (${res.status})`;
    throw new ApiError(detail, res.status);
  }
  return data;
}

export const api = {
  register: (b) => request("/api/auth/register", { method: "POST", body: b }),
  login: (b) => request("/api/auth/login", { method: "POST", body: b }),
  me: () => request("/api/auth/me"),
  analyze: (b) => request("/api/analyze", { method: "POST", body: b }),
  history: (params) => request("/api/analysis/history", { params }),
  getAnalysis: (id) => request(`/api/analysis/${id}`),
  deleteAnalysis: (id) => request(`/api/analysis/${id}`, { method: "DELETE" }),
  compare: (b) => request("/api/compare-headline", { method: "POST", body: b }),
  verifyClaim: (b) => request("/api/verify-claim", { method: "POST", body: b }),
  overview: () => request("/api/analytics/overview"),
  riskDistribution: () => request("/api/analytics/risk-distribution"),
  trends: (period, days) => request("/api/analytics/trends", { params: { period, days } }),
  phrases: () => request("/api/analytics/suspicious-phrases"),
  categories: () => request("/api/analytics/category-breakdown"),
  modelMetrics: () => request("/api/model/metrics"),
  modelStatus: () => request("/api/model/status"),
};
