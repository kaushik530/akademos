import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError, errorMessage, setUnauthorizedHandler } from "../services/api";
import { clearSession, getStoredUser, getToken, setSession } from "../services/session";
import type { AuthResponse, AuthUser } from "../types";

export type AuthStatus = "loading" | "authenticated" | "anonymous" | "unavailable";

type AuthContextValue = {
  status: AuthStatus;
  user: AuthUser | null;
  /** Message shown when the token exists but could not be verified. */
  verificationError: string | null;
  verify: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  signup: (name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const [status, setStatus] = useState<AuthStatus>(() => (getToken() ? "loading" : "anonymous"));
  const [user, setUser] = useState<AuthUser | null>(() => (getToken() ? getStoredUser() : null));
  const [verificationError, setVerificationError] = useState<string | null>(null);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const verify = useCallback(async () => {
    const token = getToken();
    if (!token) {
      setUser(null);
      setVerificationError(null);
      setStatus("anonymous");
      return;
    }

    setStatus("loading");
    setVerificationError(null);
    try {
      const me = await api.get<AuthUser>("/api/auth/me");
      if (!mounted.current) return;
      setSession(token, me);
      setUser(me);
      setStatus("authenticated");
    } catch (error) {
      if (!mounted.current) return;
      // A 401 already cleared the token inside the API client.
      if (error instanceof ApiError && error.status === 401) {
        setUser(null);
        setVerificationError(null);
        setStatus("anonymous");
        return;
      }
      // Network/5xx: keep the token and surface a visible failure instead of
      // pretending the learner is signed in or silently signing them out.
      setVerificationError(errorMessage(error));
      setStatus("unavailable");
    }
  }, []);

  // Verify any stored token against the backend on first load.
  useEffect(() => {
    void verify();
  }, [verify]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setUser(null);
      setVerificationError(null);
      setStatus("anonymous");
      // Guard against redirect loops: only leave for /login when not there.
      if (window.location.pathname !== "/login") {
        navigate("/login", { replace: true });
      }
    });
    return () => setUnauthorizedHandler(null);
  }, [navigate]);

  const login = useCallback(async (email: string, password: string) => {
    const response = await api.post<AuthResponse>(
      "/api/auth/login",
      { email, password },
      { auth: false },
    );
    setSession(response.access_token, response.user);
    setUser(response.user);
    setVerificationError(null);
    setStatus("authenticated");
  }, []);

  const signup = useCallback(async (name: string, email: string, password: string) => {
    const response = await api.post<AuthResponse>(
      "/api/auth/signup",
      { name, email, password },
      { auth: false },
    );
    setSession(response.access_token, response.user);
    setUser(response.user);
    setVerificationError(null);
    setStatus("authenticated");
  }, []);

  const logout = useCallback(() => {
    clearSession();
    setUser(null);
    setVerificationError(null);
    setStatus("anonymous");
    navigate("/login", { replace: true });
  }, [navigate]);

  const value = useMemo<AuthContextValue>(
    () => ({ status, user, verificationError, verify, login, signup, logout }),
    [status, user, verificationError, verify, login, signup, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return context;
}
