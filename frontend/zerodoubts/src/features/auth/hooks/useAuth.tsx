import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";

import { SESSION_STORAGE_KEY, UNAUTHORIZED_EVENT } from "../../../services/api";
import type { Session } from "../../../types";
import { login_api, register_api } from "../api/api";
import { AuthContext, type AuthContextValue } from "./authContext";

function readTokenExpiration(token: string): number | null {
  const payload = token.split(".")[1];
  if (!payload) return null;

  try {
    const normalized = payload.replace(/-/g, "+").replace(/_/g, "/");
    const padded = normalized.padEnd(normalized.length + ((4 - (normalized.length % 4)) % 4), "=");
    const decoded = JSON.parse(atob(padded)) as { exp?: number };
    return typeof decoded.exp === "number" ? decoded.exp : null;
  } catch {
    return null;
  }
}

function readSession(): Session | null {
  const raw = localStorage.getItem(SESSION_STORAGE_KEY);
  if (!raw) return null;

  try {
    const parsed = JSON.parse(raw) as Session;
    if (!parsed?.token || !parsed?.user?.id) {
      localStorage.removeItem(SESSION_STORAGE_KEY);
      return null;
    }

    const expiration = readTokenExpiration(parsed.token);
    if (expiration !== null && expiration <= Date.now() / 1000) {
      localStorage.removeItem(SESSION_STORAGE_KEY);
      return null;
    }

    return parsed;
  } catch {
    localStorage.removeItem(SESSION_STORAGE_KEY);
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(() => readSession());

  useEffect(() => {
    const handleUnauthorized = () => setSession(null);
    window.addEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
  }, []);

  const signIn = useCallback(async (email: string, password: string) => {
    const newSession = await login_api(email, password);
    localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(newSession));
    setSession(newSession);
    return newSession;
  }, []);

  const signUp = useCallback(
    async (name: string, email: string, password: string) => {
      await register_api(name, email, password);
      return signIn(email, password);
    },
    [signIn],
  );

  const signOut = useCallback(() => {
    localStorage.removeItem(SESSION_STORAGE_KEY);
    setSession(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      session,
      user: session?.user ?? null,
      authenticated: Boolean(session?.token),
      loading: false,
      signIn,
      signUp,
      signOut,
    }),
    [session, signIn, signUp, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
