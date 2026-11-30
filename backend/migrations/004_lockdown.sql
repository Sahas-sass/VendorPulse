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
