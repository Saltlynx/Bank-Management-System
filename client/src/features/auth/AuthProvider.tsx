import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";

import { setSessionExpiredHandler } from "../../lib/api-client";
import { tokens } from "../../lib/tokens";
import {
  fetchMe,
  login as loginRequest,
  logout as logoutRequest,
} from "./api";
import { AuthContext, type AuthContextValue, type AuthStatus } from "./auth-context";
import type { LoginRequest, User } from "./types";

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();

  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<AuthStatus>(() =>
    tokens.getRefresh() ? "loading" : "unauthenticated",
  );

  const clearSession = useCallback(() => {
    tokens.clear();
    queryClient.clear(); // Never show one user's cached data to the next.
    setUser(null);
    setStatus("unauthenticated");
  }, [queryClient]);

  // If the API client cannot refresh the token, end the session.
  useEffect(() => {
    setSessionExpiredHandler(clearSession);

    return () => setSessionExpiredHandler(null);
  }, [clearSession]);

  // On page load, restore the session if a refresh token exists.
  useEffect(() => {
    if (!tokens.getRefresh()) {
      return;
    }

    let cancelled = false;

    fetchMe()
      .then((me) => {
        if (!cancelled) {
          setUser(me);
          setStatus("authenticated");
        }
      })
      .catch(() => {
        if (!cancelled) {
          clearSession();
        }
      });

    return () => {
      cancelled = true;
    };
  }, [clearSession]);

  const login = useCallback(async (credentials: LoginRequest) => {
    const response = await loginRequest(credentials);

    tokens.set(response.access_token, response.refresh_token);

    try {
      setUser(await fetchMe());
      setStatus("authenticated");
    } catch (error) {
      tokens.clear();
      throw error;
    }
  }, []);

  // Tell the server first so the session is revoked, then clear the browser.
  const logout = useCallback(() => {
    logoutRequest()
      .catch(() => undefined)
      .finally(clearSession);
  }, [clearSession]);

  const value = useMemo<AuthContextValue>(
    () => ({ user, status, login, logout }),
    [user, status, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
