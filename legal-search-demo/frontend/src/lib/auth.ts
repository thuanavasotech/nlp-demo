// Frontend-only access gate. This is a soft "are you supposed to be here" door
// for a demo — NOT real security. The expected code lives in the bundle and the
// session marker lives in localStorage, so anyone reading the source can bypass
// it. Good enough to keep a public demo URL from being wide open; nothing more.

const STORAGE_KEY = 'legal-search-demo:access';
const TTL_MS = 7 * 24 * 60 * 60 * 1000; // 7-day expiration

// Access code: 7 characters, stored capitalized. Comparison is case-insensitive.
export const ACCESS_CODE = 'XDOTCOM';
export const CODE_LENGTH = 7;

interface Session {
  // Normalized (uppercase) code that was accepted.
  code: string;
  // Epoch ms when the session expires.
  expires: number;
}

/** Normalize user input to the canonical form used for comparison/storage. */
function normalize(code: string): string {
  return code.trim().toUpperCase();
}

/** True when the supplied code matches, case-insensitively, the access code. */
export function isValidCode(code: string): boolean {
  return normalize(code) === ACCESS_CODE;
}

/** Persist a 7-day session for a valid code. Returns false for a bad code. */
export function grantAccess(code: string): boolean {
  if (!isValidCode(code)) return false;
  if (typeof localStorage === 'undefined') return true;
  const session: Session = { code: normalize(code), expires: Date.now() + TTL_MS };
  localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  return true;
}

/** True when a non-expired session for the current access code exists. */
export function hasValidSession(): boolean {
  if (typeof localStorage === 'undefined') return false;
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!raw) return false;
  try {
    const session = JSON.parse(raw) as Session;
    if (session.code !== ACCESS_CODE) return false; // code rotated since login
    if (typeof session.expires !== 'number' || Date.now() >= session.expires) {
      localStorage.removeItem(STORAGE_KEY);
      return false;
    }
    return true;
  } catch {
    localStorage.removeItem(STORAGE_KEY);
    return false;
  }
}

/** Days remaining on the current session (rounded up), or 0 if none. */
export function daysRemaining(): number {
  if (typeof localStorage === 'undefined') return 0;
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!raw) return 0;
  try {
    const session = JSON.parse(raw) as Session;
    const ms = session.expires - Date.now();
    return ms > 0 ? Math.ceil(ms / (24 * 60 * 60 * 1000)) : 0;
  } catch {
    return 0;
  }
}

/** Clear the session (sign out). */
export function revokeAccess(): void {
  if (typeof localStorage === 'undefined') return;
  localStorage.removeItem(STORAGE_KEY);
}
