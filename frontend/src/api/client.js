/**
 * VendorPulse web dashboard API client.
 * No fabricated fallback data: if the backend is unreachable, the error is surfaced.
 */

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

function formatWindow(iso) {
  const ms = new Date(iso).getTime() - Date.now();
  if (ms <= 0) return "passed";
  const h = Math.floor(ms / 3600000);
  const m = Math.floor((ms % 3600000) / 60000);
  return `${h}h ${String(m).padStart(2, "0")}m`;
}

async function request(path, init) {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    signal: AbortSignal.timeout(15000),
  });
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new Error(body?.detail || `Request failed (${res.status})`);
  return body;
}

/** Returns { meta, zones } where meta = { mode, scenario, degraded, sources, generated_at }. */
export async function fetchPredictions(scenario = null) {
  const data = await request(`/predictions${scenario ? `?scenario=${encodeURIComponent(scenario)}` : ""}`);
  const zones = data.zones.map((z) => ({
    ...z,
    action_window: formatWindow(z.collapse_expected_at),
    location_sub: z.district,
    impact_area: `${z.registered_vendors} registered vendors`,
  }));
  const { zones: _omit, ...meta } = data;
  return { meta, zones };
}

export async function fetchScenarios() {
  return request("/scenarios");
}

export async function authorizeBridge(payload) {
  return request("/dispatch/authorize", { method: "POST", body: JSON.stringify(payload) });
}

export async function fetchBenchmarks() {
  return request("/evaluation");
}
