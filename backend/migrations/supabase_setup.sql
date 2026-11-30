-- VendorPulse: one-shot Supabase setup (002-005) for an EXISTING project that already ran 001_initial_schema.sql.
-- Paste this whole file into Supabase -> SQL Editor -> Run. Safe to run more than once.
-- (For a brand-new project, run 001_initial_schema.sql first.)

-- ===================== 002_dispatch_workflow.sql =====================
-- VendorPulse 002: dispatch workflow fields + prediction mode
-- Run after 001_initial_schema.sql in the Supabase SQL editor.

ALTER TABLE public.bridge_dispatches ADD COLUMN IF NOT EXISTS block_code TEXT;
ALTER TABLE public.bridge_dispatches ADD COLUMN IF NOT EXISTS mode TEXT NOT NULL DEFAULT 'live';
ALTER TABLE public.bridge_dispatches ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL;

ALTER TABLE public.risk_predictions ADD COLUMN IF NOT EXISTS mode TEXT NOT NULL DEFAULT 'live';

-- Collapse probability is stored as a percentage (0-100); widen p50/p90 for safety
ALTER TABLE public.risk_predictions ALTER COLUMN p50_risk TYPE NUMERIC(6, 4);
ALTER TABLE public.risk_predictions ALTER COLUMN p90_risk TYPE NUMERIC(6, 4);

-- NOTE: 001 grants anonymous users full write access ("Allow public all ..." policies).
-- Once coordinator login (Supabase Auth) is added, replace those with policies scoped to
-- `auth.role() = 'authenticated'` and use the service-role key only on the backend.

-- ===================== 003_auth.sql =====================
-- VendorPulse 003: coordinator accounts & sessions (used when the backend runs on Supabase)
-- Run after 002_dispatch_workflow.sql. Not needed in SQLite mode (tables are created automatically).

CREATE TABLE IF NOT EXISTS public.app_users (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    organization TEXT,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE TABLE IF NOT EXISTS public.app_sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES public.app_users(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL
);

ALTER TABLE public.bridge_dispatches ADD COLUMN IF NOT EXISTS created_by TEXT REFERENCES public.app_users(id);

-- These tables hold password hashes and session tokens: no anonymous access.
-- The backend must connect with the service-role key (it bypasses RLS).
ALTER TABLE public.app_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.app_sessions ENABLE ROW LEVEL SECURITY;

-- ===================== 004_lockdown.sql =====================
-- VendorPulse 004: remove anonymous access.
-- The API connects with the Supabase SECRET key, which bypasses Row Level Security, so no
-- client ever needs to read or write these tables directly. 001 granted anonymous full access
-- ("Allow public all ..."); with RLS enabled and no policies, anonymous access is denied.

DROP POLICY IF EXISTS "Allow public read zones" ON public.zones;
DROP POLICY IF EXISTS "Allow public all zones" ON public.zones;
DROP POLICY IF EXISTS "Allow public read disruptions" ON public.disruptions;
DROP POLICY IF EXISTS "Allow public all disruptions" ON public.disruptions;
DROP POLICY IF EXISTS "Allow public read risk_predictions" ON public.risk_predictions;
DROP POLICY IF EXISTS "Allow public all risk_predictions" ON public.risk_predictions;
DROP POLICY IF EXISTS "Allow public read bridge_dispatches" ON public.bridge_dispatches;
DROP POLICY IF EXISTS "Allow public all bridge_dispatches" ON public.bridge_dispatches;

ALTER TABLE public.zones ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.disruptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.risk_predictions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.bridge_dispatches ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.app_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.app_sessions ENABLE ROW LEVEL SECURITY;


-- ===================== 005_indexes.sql =====================
-- VendorPulse 005: indexes for the queries the API runs. Safe to run more than once.
CREATE INDEX IF NOT EXISTS idx_dispatches_created_at ON public.bridge_dispatches (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_evaluated_at ON public.risk_predictions (evaluated_at DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_zone ON public.risk_predictions (zone_id, evaluated_at DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON public.app_sessions (user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_expires ON public.app_sessions (expires_at);
