import type { DesiredDepth, Weekday } from "../types";

export type TrackOption = {
  value: DesiredDepth;
  label: string;
  scope: string;
  detail: string;
  available: boolean;
};

/**
 * Learning Track / Curriculum Scope options (Day 4 redesign).
 *
 * The track decides curriculum scope. Fundamentals covers the eight
 * foundational KCs; Interview-ready covers all ten including DP and Dijkstra.
 * Advanced would be a deeper treatment of the same ten KCs and stays disabled
 * until detailed advanced content exists.
 */
export const TRACK_OPTIONS: TrackOption[] = [
  {
    value: "fundamentals",
    label: "Fundamentals",
    scope: "8 foundational KCs",
    detail:
      "Arrays, Big-O, Recursion, Stack & Queue, Trees, Heaps, Graphs/BFS-DFS and Memoization.",
    available: true,
  },
  {
    value: "interview_ready",
    label: "Interview-ready",
    scope: "All 10 KCs",
    detail:
      "Everything in Fundamentals plus Dynamic Programming and Dijkstra's Algorithm. Content coverage for the full ten is still in progress, so completion across all ten cannot yet be measured.",
    available: true,
  },
  {
    value: "advanced",
    label: "Advanced",
    scope: "Deeper treatment of the same 10 KCs",
    detail:
      "Harder variants, proofs and complexity trade-offs. Detailed advanced content is not available yet.",
    available: false,
  },
];

export const WEEKDAYS: { value: Weekday; short: string; label: string }[] = [
  { value: "monday", short: "M", label: "Monday" },
  { value: "tuesday", short: "T", label: "Tuesday" },
  { value: "wednesday", short: "W", label: "Wednesday" },
  { value: "thursday", short: "T", label: "Thursday" },
  { value: "friday", short: "F", label: "Friday" },
  { value: "saturday", short: "S", label: "Saturday" },
  { value: "sunday", short: "S", label: "Sunday" },
];

export const DAY_LABELS: Record<Weekday, string> = {
  monday: "Monday",
  tuesday: "Tuesday",
  wednesday: "Wednesday",
  thursday: "Thursday",
  friday: "Friday",
  saturday: "Saturday",
  sunday: "Sunday",
};

export function trackLabel(value: DesiredDepth): string {
  return TRACK_OPTIONS.find((option) => option.value === value)?.label ?? value;
}

/** Render integer minutes as a compact "1 h 30 min" label. */
export function formatMinutes(total: number): string {
  if (!Number.isFinite(total) || total <= 0) return "—";
  const hours = Math.floor(total / 60);
  const minutes = Math.round(total % 60);
  if (hours > 0 && minutes > 0) return `${hours} h ${minutes} min`;
  if (hours > 0) return `${hours} h`;
  return `${minutes} min`;
}

/** Local ISO date (YYYY-MM-DD) for today, for date-input `min` attributes. */
export function todayIso(): string {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

/** Human-readable label for a stored ISO date, or an em dash when unset. */
export function formatDate(iso: string | null): string {
  if (!iso) return "Not set";
  const [year, month, day] = iso.split("-").map(Number);
  if (!year || !month || !day) return iso;
  return new Date(year, month - 1, day).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export const MIN_STUDY_MINUTES = 10;
export const MAX_STUDY_MINUTES = 480;
