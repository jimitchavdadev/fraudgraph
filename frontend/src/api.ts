const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8102/api/v1";

export function getToken(): string | null {
  return localStorage.getItem("fraudgraph_token");
}

export function setToken(token: string): void {
  localStorage.setItem("fraudgraph_token", token);
}

export function clearToken(): void {
  localStorage.removeItem("fraudgraph_token");
}

export async function fgFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `API Error ${res.status}`);
  return data as T;
}
