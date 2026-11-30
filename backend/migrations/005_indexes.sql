-- VendorPulse 005: indexes for the queries the API runs. Safe to run more than once.
CREATE INDEX IF NOT EXISTS idx_dispatches_created_at ON public.bridge_dispatches (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_evaluated_at ON public.risk_predictions (evaluated_at DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_zone ON public.risk_predictions (zone_id, evaluated_at DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON public.app_sessions (user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_expires ON public.app_sessions (expires_at);
