import { useCallback, useEffect, useState } from "react";
import { ArrowRight, CheckCircle2 } from "lucide-react";
import { Navigate, useNavigate } from "react-router-dom";
import StatusPanel from "../components/ui/StatusPanel";
import {
  DAY_LABELS,
  TRACK_OPTIONS,
  formatDate,
  formatMinutes,
  trackLabel,
} from "../lib/onboarding";
import { api, errorMessage } from "../services/api";
import type { OnboardingState } from "../types";

type Phase = "loading" | "ready" | "error";

function savedTimestamp(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Saved";
  return date.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default function OnboardingComplete() {
  const navigate = useNavigate();
  const [phase, setPhase] = useState<Phase>("loading");
  const [state, setState] = useState<OnboardingState | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setPhase("loading");
    setError(null);
    try {
      const data = await api.get<OnboardingState>("/api/onboarding");
      setState(data);
      setPhase("ready");
    } catch (caught) {
      setError(errorMessage(caught));
      setPhase("error");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (phase === "loading") {
    return (
      <div className="onboarding">
        <header className="onboard-head">
          <div className="logo">
            <span className="logo-mark">A</span>
            <span>
              akadem<span className="logo-accent">o</span>s
            </span>
          </div>
          <span className="save">Verifying saved preferences…</span>
        </header>
        <main className="onboard-main">
          <div className="onboard-card">
            <StatusPanel
              variant="loading"
              title="Loading your saved preferences…"
              message="The completion view reads your preferences back from the Akademos API."
            />
          </div>
        </main>
      </div>
    );
  }

  if (phase === "error") {
    return (
      <div className="onboarding">
        <header className="onboard-head">
          <div className="logo">
            <span className="logo-mark">A</span>
            <span>
              akadem<span className="logo-accent">o</span>s
            </span>
          </div>
          <span className="save">Not verified</span>
        </header>
        <main className="onboard-main">
          <div className="onboard-card">
            <StatusPanel
              variant="error"
              title="Could not verify your saved preferences"
              message={error ?? "The Akademos API did not respond."}
              action={
                <button className="primary-btn" onClick={() => void load()}>
                  Try again
                </button>
              }
            />
          </div>
        </main>
      </div>
    );
  }

  const preferences = state?.preferences ?? null;
  if (!state?.completed || !preferences) {
    return <Navigate to="/onboarding" replace />;
  }

  return (
    <div className="onboarding">
      <header className="onboard-head">
        <div className="logo">
          <span className="logo-mark">A</span>
          <span>
            akadem<span className="logo-accent">o</span>s
          </span>
        </div>
        <div className="stepper">
          {["Domain", "Track", "Schedule"].map((label) => (
            <div className="stepper-item done" key={label}>
              <span>
                <CheckCircle2 size={11} />
              </span>
              {label}
            </div>
          ))}
        </div>
        <span className="save">Saved</span>
      </header>

      <main className="onboard-main">
        <div className="onboard-intro">
          <span className="eyebrow">SETUP COMPLETE</span>
          <h1>Your learning path is saved.</h1>
          <p>
            These values were read back from your Akademos account. You can revise
            them at any time; future diagnosis and pacing will use them without
            changing your mastery evidence.
          </p>
        </div>

        <div className="onboard-card">
          <div className="saved-banner" role="status">
            <CheckCircle2 size={16} />
            <span>
              Preferences saved to PostgreSQL ·{" "}
              {savedTimestamp(preferences.updated_at)}
            </span>
          </div>

          <div className="summary-grid">
            <div className="summary-row">
              <span>Learning domain</span>
              <strong>Data Structures &amp; Algorithms</strong>
            </div>
            <div className="summary-row">
              <span>Learning track</span>
              <strong>{trackLabel(preferences.desired_depth)}</strong>
              <small className="summary-note">
                {
                  TRACK_OPTIONS.find(
                    (option) => option.value === preferences.desired_depth,
                  )?.scope
                }
              </small>
            </div>
            <div className="summary-row">
              <span>Daily study time</span>
              <strong>
                {formatMinutes(preferences.daily_study_minutes)} (
                {preferences.daily_study_minutes} min)
              </strong>
            </div>
            <div className="summary-row">
              <span>Target date</span>
              <strong>{formatDate(preferences.target_date)}</strong>
            </div>
            <div className="summary-row summary-row-wide">
              <span>Available days</span>
              <strong>
                {preferences.available_days
                  .map((day) => DAY_LABELS[day])
                  .join(", ")}
              </strong>
            </div>
          </div>

          <div className="onboard-foot">
            <span className="save-note">
              Self-reported preferences never set BKT probabilities or mastery
              labels.
            </span>
            <div className="onboard-actions">
              <button
                className="secondary-btn"
                type="button"
                onClick={() => navigate("/onboarding")}
              >
                Edit preferences
              </button>
              <button
                className="primary-btn"
                type="button"
                onClick={() => navigate("/assessment")}
              >
                Start assessment <ArrowRight size={15} />
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
