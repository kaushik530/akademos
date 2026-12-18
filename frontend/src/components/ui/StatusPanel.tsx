import type { ReactNode } from "react";
import { AlertCircle, Info, Loader2 } from "lucide-react";

type StatusPanelVariant = "loading" | "error" | "empty" | "info";

/**
 * Shared loading / failure / empty surface so no API-backed page can render a
 * blank screen or fall back to invented data.
 */
export default function StatusPanel({
  variant,
  title,
  message,
  action,
}: {
  variant: StatusPanelVariant;
  title: string;
  message?: string;
  action?: ReactNode;
}) {
  const role = variant === "error" ? "alert" : "status";

  return (
    <div className={`status-panel ${variant}`} role={role} aria-live="polite">
      <div className="status-icon">
        {variant === "loading" && <Loader2 size={18} className="status-spinner" />}
        {variant === "error" && <AlertCircle size={18} />}
        {variant === "info" && <Info size={18} />}
        {variant === "empty" && <Info size={18} />}
      </div>
      <div className="status-copy">
        <strong>{title}</strong>
        {message && <p>{message}</p>}
      </div>
      {action && <div className="status-action">{action}</div>}
    </div>
  );
}
