import AsyncStorage from '@react-native-async-storage/async-storage';
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react';

import { api } from './api';
import { notifyNewCritical } from './notifications';
import type { PredictionsResponse, Scenario } from './types';

const CACHE_KEY = (scenario: string | null) => `vp:predictions:${scenario ?? 'live'}`;
const SETTINGS_KEY = 'vp:settings';
const AUTO_REFRESH_MS = 10 * 60 * 1000;

interface Settings {
  scenario: string | null;
}

interface AppState {
  data: PredictionsResponse | null;
  /** True when `data` came from the on-device cache because the server was unreachable */
  fromCache: boolean;
  loading: boolean;
  error: string | null;
  scenarios: Scenario[];
  settings: Settings;
  setScenario: (id: string | null) => void;
  reload: (opts?: { force?: boolean }) => Promise<void>;
}

const Ctx = createContext<AppState | null>(null);

export function AppStateProvider({ children }: { children: ReactNode }) {
  const [data, setData] = useState<PredictionsResponse | null>(null);
  const [fromCache, setFromCache] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [settings, setSettings] = useState<Settings>({ scenario: null });
  const [settingsLoaded, setSettingsLoaded] = useState(false);
  const lastCritical = useRef<Set<string> | null>(null);

  useEffect(() => {
    AsyncStorage.getItem(SETTINGS_KEY)
      .then((raw) => raw && setSettings((s) => ({ ...s, ...JSON.parse(raw) })))
      .finally(() => setSettingsLoaded(true));
  }, []);

  const saveSettings = useCallback((next: Settings) => {
    setSettings(next);
    AsyncStorage.setItem(SETTINGS_KEY, JSON.stringify(next));
  }, []);

  const reload = useCallback(
    async ({ force = false }: { force?: boolean } = {}) => {
      const scenario = settings.scenario;
      setLoading(true);
      try {
        const fresh = force ? await api.refresh(scenario) : await api.predictions(scenario);
        setData(fresh);
        setFromCache(false);
        setError(null);
        AsyncStorage.setItem(CACHE_KEY(scenario), JSON.stringify(fresh));

        // Alert only on zones that became CRITICAL since the last load (not on first load)
        const critical = fresh.zones.filter((z) => z.status === 'CRITICAL');
        if (lastCritical.current) {
          const newOnes = critical.filter((z) => !lastCritical.current!.has(z.zone_id));
          notifyNewCritical(newOnes, fresh.mode === 'scenario' ? 'SCENARIO' : 'LIVE').catch(() => {});
        }
        lastCritical.current = new Set(critical.map((z) => z.zone_id));
      } catch (e: any) {
        setError(e?.message ?? 'Unknown error');
        const cached = await AsyncStorage.getItem(CACHE_KEY(scenario));
        if (cached) {
          setData(JSON.parse(cached));
          setFromCache(true);
        }
      } finally {
        setLoading(false);
      }
    },
    [settings.scenario],
  );

  // Reload on start and whenever the scenario changes; poll in the background
  useEffect(() => {
    if (!settingsLoaded) return;
    lastCritical.current = null;
    // Fetching from the server on mount / scenario change is the intended use of this effect
    // eslint-disable-next-line react-hooks/set-state-in-effect
    reload();
    api.scenarios().then(setScenarios).catch(() => {});
    const t = setInterval(() => reload(), AUTO_REFRESH_MS);
    return () => clearInterval(t);
  }, [settingsLoaded, reload]);

  const value: AppState = {
    data,
    fromCache,
    loading,
    error,
    scenarios,
    settings,
    setScenario: (scenario) => saveSettings({ ...settings, scenario }),
    reload,
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAppState() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error('useAppState must be used inside AppStateProvider');
  return ctx;
}
