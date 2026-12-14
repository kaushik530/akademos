import type { AuthUser } from "../types";

/**
 * Single source of truth for the stored authentication session.
 * The token key matches the convention already used by the existing login page.
 */
const TOKEN_KEY = "akademosToken";
const USER_KEY = "akademosUser";
/** Retired Day 1 flag. Cleared so no code can treat it as authentication. */
const LEGACY_FLAG_KEY = "akademosAuthenticated";

export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function getStoredUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem(USER_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<AuthUser>;
    if (
      typeof parsed?.id !== "number" ||
      typeof parsed?.name !== "string" ||
      typeof parsed?.email !== "string"
    ) {
      return null;
    }
    return {
      id: parsed.id,
      name: parsed.name,
      email: parsed.email,
      created_at: typeof parsed.created_at === "string" ? parsed.created_at : "",
    };
  } catch {
    return null;
  }
}

export function setSession(token: string, user: AuthUser): void {
  try {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    localStorage.removeItem(LEGACY_FLAG_KEY);
  } catch {
    // Storage unavailable (private mode / quota). The in-memory auth state
    // still works for this tab; nothing is fabricated on disk.
  }
}

export function clearSession(): void {
  try {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    localStorage.removeItem(LEGACY_FLAG_KEY);
  } catch {
    // Ignore storage failures while clearing.
  }
}
