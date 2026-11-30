import * as SecureStore from 'expo-secure-store';
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { Platform } from 'react-native';

import { api, setAuthToken, setUnauthorizedHandler } from './api';
import type { User } from './types';

const TOKEN_KEY = 'vp.session.token';
const USER_KEY = 'vp.session.user';

/** SecureStore (Keychain / Keystore) on device; localStorage on web, where SecureStore is unavailable. */
const storage = {
  get: (k: string) => (Platform.OS === 'web' ? Promise.resolve(localStorage.getItem(k)) : SecureStore.getItemAsync(k)),
  set: (k: string, v: string) => (Platform.OS === 'web' ? Promise.resolve(localStorage.setItem(k, v)) : SecureStore.setItemAsync(k, v)),
  del: (k: string) => (Platform.OS === 'web' ? Promise.resolve(localStorage.removeItem(k)) : SecureStore.deleteItemAsync(k)),
};

type Status = 'loading' | 'signedOut' | 'signedIn';

interface AuthState {
  status: Status;
  user: User | null;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (input: { name: string; email: string; password: string; organization?: string }) => Promise<void>;
  signOut: () => Promise<void>;
}

const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<Status>('loading');
  const [user, setUser] = useState<User | null>(null);

  const clear = useCallback(async () => {
    setAuthToken(null);
    setUser(null);
    setStatus('signedOut');
    await Promise.all([storage.del(TOKEN_KEY), storage.del(USER_KEY)]);
  }, []);

  const persist = useCallback(async (token: string, u: User) => {
    setAuthToken(token);
    setUser(u);
    setStatus('signedIn');
    await Promise.all([storage.set(TOKEN_KEY, token), storage.set(USER_KEY, JSON.stringify(u))]);
  }, []);

  // Restore the session on launch. If the server is unreachable we keep the cached user so the
  // coordinator can still read saved data offline; an explicit 401 signs them out.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      const [token, cachedUser] = await Promise.all([storage.get(TOKEN_KEY), storage.get(USER_KEY)]);
      if (cancelled) return;
      if (!token) {
        setStatus('signedOut');
        return;
      }
      setAuthToken(token);
      try {
        const me = await api.me();
        if (cancelled) return;
        setUser(me);
        setStatus('signedIn');
        storage.set(USER_KEY, JSON.stringify(me));
      } catch (e: any) {
        if (cancelled) return;
        if (e?.status === 401) {
          await clear();
        } else if (cachedUser) {
          setUser(JSON.parse(cachedUser));
          setStatus('signedIn');
        } else {
          setStatus('signedOut');
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [clear]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      clear();
    });
    return () => setUnauthorizedHandler(null);
  }, [clear]);

  const value = useMemo<AuthState>(
    () => ({
      status,
      user,
      signIn: async (email, password) => {
        const res = await api.login(email, password);
        await persist(res.token, res.user);
      },
      signUp: async (input) => {
        const res = await api.register(input);
        await persist(res.token, res.user);
      },
      signOut: async () => {
        api.logout().catch(() => {});
        await clear();
      },
    }),
    [status, user, persist, clear],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
