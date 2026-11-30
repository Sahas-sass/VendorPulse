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
