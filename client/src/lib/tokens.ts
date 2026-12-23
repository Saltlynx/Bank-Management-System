const REFRESH_KEY = "bank.refresh_token";

// The access token lives only in memory, so it disappears on reload.
let accessToken: string | null = null;

function readRefreshToken(): string | null {
  try {
    return localStorage.getItem(REFRESH_KEY);
  } catch {
    return null; // storage blocked (private mode, policy, ...)
  }
}

export const tokens = {
  getAccess: (): string | null => accessToken,
  getRefresh: readRefreshToken,

  set(access: string, refresh: string): void {
    accessToken = access;
    try {
      localStorage.setItem(REFRESH_KEY, refresh);
    } catch {
      // The session simply will not survive a reload.
    }
  },

  clear(): void {
    accessToken = null;
    try {
      localStorage.removeItem(REFRESH_KEY);
    } catch {
      // Nothing to clear.
    }
  },
};
