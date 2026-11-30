import type { AuthResponse, Benchmark, Dispatch, DispatchStatus, PredictionsResponse, Scenario, User } from './types';

/**
 * Backend base URL. On a physical phone `localhost` is the phone itself, so set
 * EXPO_PUBLIC_API_BASE in mobile/.env to your computer's LAN IP (e.g. http://192.168.1.20:8000/api)
 * or to the deployed backend.
 */
export const API_BASE = (process.env.EXPO_PUBLIC_API_BASE ?? 'http://localhost:8000/api').replace(/\/$/, '');

// Long enough for a free-tier server to wake from sleep (Render: ~30-60 s)
const TIMEOUT_MS = 70000;

let authToken: string | null = null;
let onUnauthorized: (() => void) | null = null;

export function setAuthToken(token: string | null) {
  authToken = token;
}

export function setUnauthorizedHandler(fn: (() => void) | null) {
  onUnauthorized = fn;
}

/** Error carrying the HTTP status so callers can tell "signed out" from "offline". */
export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

function describe(detail: unknown, status: number): string {
  if (typeof detail === 'string') return detail;
  // FastAPI validation errors: [{loc, msg}, ...]
  if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg).replace(/^Value error, /, '');
  return `Request failed (${status})`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
        ...(init?.headers ?? {}),
      },
      signal: controller.signal,
    });
    const text = await res.text();
    let body: any = null;
    try {
      body = text ? JSON.parse(text) : null;
    } catch {
      body = null;
    }
    if (!res.ok) {
      if (res.status === 401 && authToken && !path.startsWith('/auth/')) onUnauthorized?.();
      throw new ApiError(describe(body?.detail, res.status), res.status);
    }
    return body as T;
  } catch (e: any) {
    if (e?.name === 'AbortError') throw new ApiError('The server did not respond in time. Check your connection and try again.', 0);
    if (e instanceof TypeError) throw new ApiError('Cannot reach the VendorPulse server. Check your connection.', 0);
    throw e;
  } finally {
    clearTimeout(timer);
  }
}

const qs = (scenario: string | null) => (scenario ? `?scenario=${encodeURIComponent(scenario)}` : '');

export const api = {
  login: (email: string, password: string) =>
    request<AuthResponse>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (body: { name: string; email: string; password: string; organization?: string }) =>
    request<AuthResponse>('/auth/register', { method: 'POST', body: JSON.stringify(body) }),
  me: () => request<User>('/auth/me'),
  logout: () => request<null>('/auth/logout', { method: 'POST' }),
  predictions: (scenario: string | null) => request<PredictionsResponse>(`/predictions${qs(scenario)}`),
  refresh: (scenario: string | null) => request<PredictionsResponse>(`/pipeline/refresh${qs(scenario)}`, { method: 'POST' }),
  scenarios: () => request<Scenario[]>('/scenarios'),
  dispatches: () => request<Dispatch[]>('/dispatches'),
  authorize: (body: {
    zone_id: string;
    capital_authorized_lkr?: number;
    scenario?: string | null;
    notes?: string;
  }) => request<Dispatch>('/dispatch/authorize', { method: 'POST', body: JSON.stringify(body) }),
  updateDispatch: (id: string, status: DispatchStatus) =>
    request<Dispatch>(`/dispatches/${encodeURIComponent(id)}`, { method: 'PATCH', body: JSON.stringify({ status }) }),
  benchmarks: () => request<Benchmark[]>('/evaluation'),
};
