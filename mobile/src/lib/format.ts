import type { RiskStatus } from './types';

export const STATUS_META: Record<RiskStatus, { label: string; color: string; bg: string }> = {
  CRITICAL: { label: 'Critical', color: '#E11D48', bg: 'rgba(225,29,72,0.12)' },
  HIGH_RISK: { label: 'High risk', color: '#D97706', bg: 'rgba(217,119,6,0.14)' },
  MONITOR: { label: 'Monitor', color: '#059669', bg: 'rgba(5,150,105,0.12)' },
};

export function lkr(n: number): string {
  if (n >= 1_000_000) return `Rs ${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `Rs ${Math.round(n / 1_000)}k`;
  return `Rs ${Math.round(n)}`;
}

/** "in 37h", "in 2h 15m", "passed" */
export function countdown(iso: string | null | undefined, now = Date.now()): string {
  if (!iso) return '—';
  const ms = new Date(iso).getTime() - now;
  if (ms <= 0) return 'passed';
  const h = Math.floor(ms / 3_600_000);
  const m = Math.floor((ms % 3_600_000) / 60_000);
  return h >= 10 ? `${h}h` : `${h}h ${m}m`;
}

export function timeAgo(iso: string, now = Date.now()): string {
  const mins = Math.max(0, Math.round((now - new Date(iso).getTime()) / 60_000));
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins} min ago`;
  const h = Math.round(mins / 60);
  return h < 24 ? `${h}h ago` : `${Math.round(h / 24)}d ago`;
}

export function weekday(isoDate: string): string {
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });
}
