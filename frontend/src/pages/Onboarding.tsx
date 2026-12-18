import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  Binary,
  Check,
  Clock,
  GraduationCap,
  Loader2,
  Lock,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import StatusPanel from "../components/ui/StatusPanel";
import {
  DAY_LABELS,
  MAX_STUDY_MINUTES,
  MIN_STUDY_MINUTES,
  TRACK_OPTIONS,
  WEEKDAYS,
  formatMinutes,
  todayIso,
} from "../lib/onboarding";
import { api, errorMessage } from "../services/api";
import type {
  DesiredDepth,
  OnboardingPayload,
  OnboardingState,
  Weekday,
} from "../types";

type Phase = "loading" | "ready" | "saving" | "error";
type ActiveTrack = "fundamentals" | "interview_ready";

type FieldErrors = Partial<
  Record<"track" | "minutes" | "days" | "targetDate", string>
>;

function savedLabel(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Saved preferences loaded";
  return `Saved ${date.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  })}`;
}

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

export default function Onboarding() {
  const navigate = useNavigate();

  const [phase, setPhase] = useState<Phase>("loading");
  const [loadError, setLoadError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [loadedPreferences, setLoadedPreferences] = useState<
    OnboardingState["preferences"]
  >(null);

  const [track, setTrack] = useState<ActiveTrack | null>(null);
  const [minutesInput, setMinutesInput] = useState("60");
  const [targetDateInput, setTargetDateInput] = useState("");
  const [days, setDays] = useState<Weekday[]>([]);

  const savingRef = useRef(false);
  const today = todayIso();

  const load = useCallback(async () => {
    setPhase("loading");
    setLoadError(null);
    setSaveError(null);
    setFieldErrors({});
    try {
      const data = await api.get<OnboardingState>("/api/onboarding");
      if (data.completed && data.preferences) {
        const stored = data.preferences;
        // A stored ``advanced`` value (future enablement) has no selectable
        // track today; leave the selector empty so the learner picks a
        // currently supported scope instead of silently changing tracks.
        setTrack(
          stored.desired_depth === "fundamentals" ||
            stored.desired_depth === "interview_ready"
            ? stored.desired_depth
            : null,
        );
        setMinutesInput(String(stored.daily_study_minutes));
        setTargetDateInput(stored.target_date ?? "");
        setDays(stored.available_days);
        setLoadedPreferences(stored);
      } else {
        setTrack(null);
        setMinutesInput("60");
        setTargetDateInput("");
        setDays([]);
        setLoadedPreferences(null);
      }
      setPhase("ready");
    } catch (error) {
      setLoadError(errorMessage(error));
      setPhase("error");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const minutes = Number(minutesInput);
  const minutesValid =
    minutesInput.trim() !== "" &&
    Number.isInteger(minutes) &&
    minutes >= MIN_STUDY_MINUTES &&
    minutes <= MAX_STUDY_MINUTES;

  const trimmedTarget = targetDateInput.trim();
  const targetDateValid =
    trimmedTarget === "" ||
    (ISO_DATE.test(trimmedTarget) && trimmedTarget >= today);

  const steps = [
    { label: "Domain", done: true },
    { label: "Track", done: track !== null },
    {
      label: "Schedule",
      done: minutesValid && days.length > 0 && targetDateValid,
    },
  ];
  const activeStep = steps.findIndex((step) => !step.done);

  const toggleDay = (day: Weekday) => {
    setDays((current) =>
      current.includes(day)
        ? current.filter((value) => value !== day)
        : [...current, day],
    );
    setFieldErrors((errors) => ({ ...errors, days: undefined }));
    setSaveError(null);
  };

  const validate = (): boolean => {
    const errors: FieldErrors = {};
    if (!track) {
      errors.track = "Choose a learning track.";
    }
    if (!minutesValid) {
      errors.minutes = `Enter a whole number of minutes between ${MIN_STUDY_MINUTES} and ${MAX_STUDY_MINUTES}.`;
    }
    if (days.length === 0) {
      errors.days = "Select at least one day you can study.";
    }
    if (!targetDateValid) {
      errors.targetDate = "Choose today or a future date, or leave it blank.";
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const save = useCallback(async () => {
    if (savingRef.current || phase === "saving") return;
    setSaveError(null);
    if (!validate() || !track) return;

    savingRef.current = true;
    setPhase("saving");

    const payload: OnboardingPayload = {
      desired_depth: track,
      daily_study_minutes: minutes,
      available_days: days,
      target_date: trimmedTarget === "" ? null : trimmedTarget,
    };

    try {
      await api.put<OnboardingState>("/api/onboarding", payload);
      navigate("/onboarding/complete", { replace: true });
    } catch (error) {
      setSaveError(errorMessage(error));
      setPhase("ready");
    } finally {
      savingRef.current = false;
    }
  }, [track, minutes, days, trimmedTarget, navigate, phase, minutesValid, targetDateValid]);

  const selectTrack = (value: DesiredDepth) => {
    if (value !== "fundamentals" && value !== "interview_ready") return;
    setTrack(value);
    setFieldErrors((errors) => ({ ...errors, track: undefined }));
    setSaveError(null);
  };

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
          {steps.map((step, index) => (
            <div
              className={`stepper-item ${step.done ? "done" : index === activeStep ? "active" : ""}`}
              key={step.label}
            >
              <span>{step.done ? <Check size={11} /> : index + 1}</span>
              {step.label}
            </div>
          ))}
        </div>
        <span className="save">
          {phase === "saving"
            ? "Saving…"
            : loadedPreferences
              ? savedLabel(loadedPreferences.updated_at)
              : "Not saved yet"}
        </span>
      </header>

      <main className="onboard-main">
        <div className="onboard-intro">
          <span className="eyebrow">SET UP YOUR LEARNING PATH</span>
          <h1>Choose your scope and study rhythm.</h1>
          <p>
            Pick how much of the DSA curriculum you want to cover and when you
            can study. Akademos learns what you know from assessment answers —
            nothing here changes your mastery evidence or marks a concept as
            known.
          </p>
        </div>

        {phase === "loading" && (
          <div className="onboard-card">
            <StatusPanel
              variant="loading"
              title="Loading your saved preferences…"
              message="Preferences come from the Akademos API, not from this browser."
            />
          </div>
        )}

        {phase === "error" && (
          <div className="onboard-card">
            <StatusPanel
              variant="error"
              title="Could not load your preferences"
              message={loadError ?? "The Akademos API did not respond."}
              action={
                <button className="primary-btn" onClick={() => void load()}>
                  Try again
                </button>
              }
            />
          </div>
        )}

        {(phase === "ready" || phase === "saving") && (
          <div className="onboard-card">
            <section className="onboard-section">
              <div className="section-head">
                <span className="micro">01 · LEARNING DOMAIN</span>
              </div>
              <div className="fixed-subject">
                <div className="subject-icon">
                  <Binary size={17} />
                </div>
                <div>
                  <strong>Data Structures &amp; Algorithms</strong>
                  <small>Active domain for this MVP.</small>
                </div>
                <span className="badge dark">DSA</span>
              </div>
              <div className="fixed-subject domain-soon">
                <div className="subject-icon">
                  <Lock size={15} />
                </div>
                <div>
                  <strong>Other subjects</strong>
                  <small>More domains will be added later.</small>
                </div>
                <span className="badge">Coming soon</span>
              </div>
            </section>

            <section className="onboard-section">
              <div className="section-head">
                <span className="micro">02 · LEARNING TRACK</span>
                <p>Curriculum scope — deeper tracks may need more time.</p>
              </div>
              <div
                className="level-list"
                role="group"
                aria-label="Learning track"
              >
                {TRACK_OPTIONS.map((option) => {
                  const selected = track === option.value;
                  return (
                    <button
                      key={option.value}
                      type="button"
                      className={`level ${selected ? "selected" : ""} ${option.available ? "" : "level-disabled"}`}
                      aria-pressed={option.available ? selected : undefined}
                      disabled={!option.available}
                      title={
                        option.available
                          ? undefined
                          : "Coming soon — detailed advanced content is not available yet."
                      }
                      onClick={() => selectTrack(option.value)}
                    >
                      <span>
                        <GraduationCap size={14} />
                      </span>
                      <div>
                        <strong>
                          {option.label}
                          {!option.available && (
                            <span className="level-soon">Coming soon</span>
                          )}
                        </strong>
                        <small>{option.scope}</small>
                        <small>{option.detail}</small>
                      </div>
                      {option.available ? (
                        selected && <Check size={16} />
                      ) : (
                        <Lock size={14} />
                      )}
                    </button>
                  );
                })}
              </div>
              {fieldErrors.track && (
                <p className="field-error" role="alert">
                  {fieldErrors.track}
                </p>
              )}
            </section>

            <section className="onboard-section">
              <div className="section-head">
                <span className="micro">03 · DAILY STUDY TIME</span>
              </div>
              <label htmlFor="daily-study-minutes">Minutes per day</label>
              <div className="number-field">
                <input
                  id="daily-study-minutes"
                  type="number"
                  inputMode="numeric"
                  min={MIN_STUDY_MINUTES}
                  max={MAX_STUDY_MINUTES}
                  step={5}
                  value={minutesInput}
                  disabled={phase === "saving"}
                  aria-describedby="daily-study-minutes-hint"
                  onChange={(event) => {
                    setMinutesInput(event.target.value);
                    setFieldErrors((errors) => ({
                      ...errors,
                      minutes: undefined,
                    }));
                    setSaveError(null);
                  }}
                />
                <span>MIN / DAY</span>
              </div>
              <p id="daily-study-minutes-hint" className="field-hint">
                {minutesValid
                  ? `That is ${formatMinutes(minutes)} each day on the days you select.`
                  : `Enter a whole number between ${MIN_STUDY_MINUTES} and ${MAX_STUDY_MINUTES} minutes.`}
              </p>
              {fieldErrors.minutes && (
                <p className="field-error" role="alert">
                  {fieldErrors.minutes}
                </p>
              )}
            </section>

            <section className="onboard-section">
              <div className="section-head">
                <span className="micro">04 · AVAILABLE DAYS</span>
                <p>Weekdays and weekends are both supported.</p>
              </div>
              <div className="days" role="group" aria-label="Available days">
                {WEEKDAYS.map((day) => {
                  const selected = days.includes(day.value);
                  return (
                    <button
                      key={day.value}
                      type="button"
                      className={selected ? "on" : ""}
                      aria-pressed={selected}
                      aria-label={day.label}
                      title={day.label}
                      onClick={() => toggleDay(day.value)}
                    >
                      {day.short}
                    </button>
                  );
                })}
              </div>
              <p className="field-hint">
                {days.length > 0
                  ? `Selected: ${days.map((day) => DAY_LABELS[day]).join(", ")}.`
                  : "Select at least one day you can study."}
              </p>
              {fieldErrors.days && (
                <p className="field-error" role="alert">
                  {fieldErrors.days}
                </p>
              )}
            </section>

            <section className="onboard-section">
              <div className="section-head">
                <span className="micro">05 · TARGET DATE — OPTIONAL</span>
              </div>
              <label htmlFor="target-date">Target date</label>
              <div className="number-field date-field">
                <input
                  id="target-date"
                  type="date"
                  min={today}
                  value={targetDateInput}
                  disabled={phase === "saving"}
                  aria-describedby="target-date-hint"
                  onChange={(event) => {
                    setTargetDateInput(event.target.value);
                    setFieldErrors((errors) => ({
                      ...errors,
                      targetDate: undefined,
                    }));
                    setSaveError(null);
                  }}
                />
              </div>
              <p id="target-date-hint" className="field-hint">
                Leave blank if you have no date in mind. This is your target,
                not a guaranteed completion date — a future scheduler will use
                it to judge whether the chosen scope fits the time you have.
              </p>
              {fieldErrors.targetDate && (
                <p className="field-error" role="alert">
                  {fieldErrors.targetDate}
                </p>
              )}
            </section>

            {saveError && (
              <div className="onboard-error" role="alert">
                {saveError}
              </div>
            )}

            <div className="onboard-foot">
              <span className="save-note">
                <Clock size={12} />{" "}
                {loadedPreferences
                  ? "Saving replaces your current preferences."
                  : "Nothing is saved until you press Save preferences."}
              </span>
              <div className="onboard-actions">
                <button
                  className="primary-btn"
                  type="button"
                  disabled={phase === "saving"}
                  onClick={() => void save()}
                >
                  {phase === "saving" ? (
                    <>
                      <Loader2 size={15} className="status-spinner" /> Saving…
                    </>
                  ) : (
                    <>
                      Save preferences <ArrowRight size={15} />
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
