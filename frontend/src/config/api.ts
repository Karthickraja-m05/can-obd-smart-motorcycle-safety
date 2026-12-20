const RAW_BACKEND_URL = (import.meta.env.VITE_BACKEND_URL ?? "").trim().replace(/\/+$/, "");

export function apiUrl(path: string): string {
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return RAW_BACKEND_URL ? `${RAW_BACKEND_URL}${normalized}` : normalized;
}

export function wsUrl(path: string = "/ws/telemetry"): string {
  const normalized = path.startsWith("/") ? path : `/${path}`;
  if (RAW_BACKEND_URL) {
    const wsBase = RAW_BACKEND_URL.replace(/^https:\/\//i, "wss://").replace(/^http:\/\//i, "ws://");
    return `${wsBase}${normalized}`;
  }
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${protocol}//${window.location.host}${normalized}`;
}
