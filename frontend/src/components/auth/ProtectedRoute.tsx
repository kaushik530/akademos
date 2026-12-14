import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import StatusPanel from "../ui/StatusPanel";

/**
 * Gate for authenticated pages. Authentication is derived from a stored token
 * that the backend has verified, never from a hardcoded flag.
 */
export default function ProtectedRoute({ children }: { children: ReactNode }) {
  const { status, verify, verificationError } = useAuth();
  const location = useLocation();

  if (status === "loading") {
    return (
      <div className="app-state">
        <StatusPanel variant="loading" title="Checking your session…" />
      </div>
    );
  }

  if (status === "unavailable") {
    return (
      <div className="app-state">
        <StatusPanel
          variant="error"
          title="Cannot verify your session"
          message={
            verificationError ??
            "The Akademos API is unreachable. Your session was kept; retry when the backend is running."
          }
          action={
            <button className="primary-btn" onClick={() => void verify()}>
              Retry
            </button>
          }
        />
      </div>
    );
  }

  if (status === "anonymous") {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  return <>{children}</>;
}
