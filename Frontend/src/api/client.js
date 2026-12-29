export class ApiError extends Error {
  constructor(message, { status = 0, payload = null, retryAfter = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
    this.retryAfter = retryAfter;
  }
}

function getCookie(name) {
  const m = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return m ? decodeURIComponent(m[1]) : "";
}

let csrfToken = "";
export function setCsrfToken(token) { csrfToken = token || ""; }
export function getCsrfToken() { return csrfToken || getCookie("csrftoken"); }

async function parseBody(res) {
  const text = await res.text();
  if (!text) return null;
  try { return JSON.parse(text); } catch { return text; }
}

export async function request(path, options = {}) {
  const url = path.startsWith("http") ? path : `/api${path.startsWith("/") ? "" : "/"}${path}`;
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers || {});
  const isWrite = !["GET", "HEAD", "OPTIONS"].includes(method);
  if (options.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (isWrite) {
    const token = getCsrfToken();
    if (token) headers.set("X-CSRFToken", token);
  }
  let res;
  try {
    res = await fetch(url, { credentials: "include", ...options, method, headers });
  } catch {
    throw new ApiError("Network error. Check your connection.", { status: 0, payload: null });
  }
  if (res.status === 204) return null;
  const payload = await parseBody(res);
  if (!res.ok) {
    const retryAfter = res.headers.get("Retry-After");
    const message = (payload && typeof payload === "object" && (payload.detail || payload.message))
      || (typeof payload === "string" && payload) || `Request failed (${res.status})`;
    throw new ApiError(message, { status: res.status, payload, retryAfter: retryAfter ? Number(retryAfter) : null });
  }
  return payload;
}

export function fieldError(payload, field) {
  const f = payload?.fields?.[field];
  if (Array.isArray(f)) return f.join(" ");
  if (typeof f === "string") return f;
  return "";
}
