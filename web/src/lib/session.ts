/** Keeps the login token between page loads. */

const STORAGE_KEY = "token";
/** Fired on `window` when someone signs in or out. */
export const SESSION_CHANGED = "session-changed";

/** Returns the saved token, or null when signed out. */
export function readToken(): string | null {
  return localStorage.getItem(STORAGE_KEY);
}

/** Saves the token after signing in, or forgets it when given null. */
export function saveToken(token: string | null): void {
  if (token) localStorage.setItem(STORAGE_KEY, token);
  else localStorage.removeItem(STORAGE_KEY);
  window.dispatchEvent(new Event(SESSION_CHANGED));
}
