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
