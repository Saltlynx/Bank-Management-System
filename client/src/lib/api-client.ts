import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";

import { tokens } from "./tokens";

type RetriableConfig = InternalAxiosRequestConfig & { _retried?: boolean };
type RefreshResponse = { access_token: string; refresh_token: string };

export const apiClient = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
});

// Called when the session cannot be saved (the refresh token is gone or rejected).
let onSessionExpired: (() => void) | null = null;
export function setSessionExpiredHandler(handler: (() => void) | null): void {
  onSessionExpired = handler;
}

apiClient.interceptors.request.use((config) => {
  const token = tokens.getAccess();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// If several requests fail at once, they all wait for ONE refresh.
let refreshPromise: Promise<string> | null = null;

async function refreshAccessToken(): Promise<string> {
  const refreshToken = tokens.getRefresh();
  if (!refreshToken) {
    throw new Error("No refresh token");
  }
  // Plain axios, not apiClient, so this call can never trigger the interceptor.
  const { data } = await axios.post<RefreshResponse>("/api/v1/auth/refresh", {
    refresh_token: refreshToken,
  });
  tokens.set(data.access_token, data.refresh_token);
  return data.access_token;
}

// One shared refresh, used by the interceptor below and by live streams.
export function refreshSession(): Promise<string> {
  refreshPromise ??= refreshAccessToken().finally(() => {
    refreshPromise = null;
  });
  return refreshPromise;
}

const NO_REFRESH_PATHS = ["/auth/login", "/auth/refresh"];

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetriableConfig | undefined;
    const isAuthCall = NO_REFRESH_PATHS.some((path) => original?.url?.startsWith(path));

    if (error.response?.status !== 401 || !original || original._retried || isAuthCall) {
      return Promise.reject(error);
    }
    original._retried = true;

    let newToken: string;
    try {
      newToken = await refreshSession();
    } catch {
      tokens.clear();
      onSessionExpired?.();
      return Promise.reject(error);
    }

    original.headers.Authorization = `Bearer ${newToken}`;
    return apiClient(original);
  },
);
