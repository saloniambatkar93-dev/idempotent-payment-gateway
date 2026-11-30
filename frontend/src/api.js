// Tiny API client. Every call goes to the FastAPI backend.
const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export const getToken = () => localStorage.getItem("token");

async function request(path, { method = "GET", body, headers = {}, form } = {}) {
  const h = { ...headers };
  const token = getToken();
  if (token) h.Authorization = `Bearer ${token}`;
  let payload;
  if (form) { h["Content-Type"] = "application/x-www-form-urlencoded"; payload = new URLSearchParams(form); }
  else if (body) { h["Content-Type"] = "application/json"; payload = JSON.stringify(body); }
  const res = await fetch(BASE + path, { method, headers: h, body: payload });
  let data = null;
  try { data = await res.json(); } catch { /* empty body */ }
  if (!res.ok) {
    const d = data?.detail;
    const msg = Array.isArray(d) ? d.map((e) => e.msg).join(", ") : d || `Request failed (${res.status})`;
    const err = new Error(msg); err.status = res.status; throw err;
  }
  return { data, status: res.status, replayed: res.headers.get("Idempotent-Replayed") === "true" };
}

export const api = {
  register: (b) => request("/auth/register", { method: "POST", body: b }),
  login: (email, password) => request("/auth/login", { method: "POST", form: { username: email, password } }),
  summary: () => request("/payments/summary"),
  list: (status) => request("/payments" + (status ? `?status=${status}` : "")),
  get: (id) => request(`/payments/${id}`),
  retry: (id) => request(`/payments/${id}/retry`, { method: "POST" }),
  pay: (body, key) => request("/payments", { method: "POST", body, headers: { "Idempotency-Key": key } }),
  adminTransactions: (status) => request("/admin/transactions" + (status ? `?status=${status}` : "")),
  adminStats: () => request("/admin/stats"),
};
