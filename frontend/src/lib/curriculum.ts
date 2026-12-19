import type {
  ConceptProgress,
  CurriculumMasteryStatus,
  CurriculumScope,
  ModuleProgress,
  ProgressSummary,
} from "../types";

export type BadgeTone = "neutral" | "good" | "warn" | "dark";

export const CURRICULUM_SCOPES: {
  value: CurriculumScope;
  label: string;
  short: string;
}[] = [
  { value: "fundamentals", label: "Fundamentals", short: "Fundamentals" },
  { value: "interview_ready", label: "Interview ready", short: "Interview" },
];

export function scopeLabel(scope: CurriculumScope): string {
  return CURRICULUM_SCOPES.find((item) => item.value === scope)?.label ?? scope;
}

export const MASTERY_STATUS_LABELS: Record<string, string> = {
  not_started: "Not started",
  learning: "Learning",
  weak: "Needs practice",
  mastered: "Mastered",
};

export const MASTERY_STATUS_TONES: Record<string, BadgeTone> = {
  not_started: "neutral",
  learning: "neutral",
  weak: "warn",
  mastered: "good",
};

export function masteryStatusLabel(status: CurriculumMasteryStatus): string {
  return MASTERY_STATUS_LABELS[status] ?? status;
}

export function masteryStatusTone(status: CurriculumMasteryStatus): BadgeTone {
  return MASTERY_STATUS_TONES[status] ?? "neutral";
}

export const MODULE_STATUS_LABELS: Record<string, string> = {
  not_started: "Not started",
  in_progress: "In progress",
  completed: "Completed",
  locked: "Locked",
};

export function moduleStatusTone(status: string): BadgeTone {
  if (status === "completed") return "good";
  if (status === "in_progress") return "warn";
  return "neutral";
}

export function moduleStatusLabel(status: string): string {
  return MODULE_STATUS_LABELS[status] ?? status;
}

/** Flatten a progress module's topic -> subtopic -> concept hierarchy. */
export function moduleConcepts(module: ModuleProgress): ConceptProgress[] {
  return module.topics.flatMap((topic) =>
    topic.subtopics.flatMap((subtopic) => subtopic.concepts),
  );
}

/** Flatten every concept across all modules in curriculum order. */
export function progressConcepts(modules: ModuleProgress[]): ConceptProgress[] {
  return modules.flatMap(moduleConcepts);
}

/** Unmet hard prerequisites for display on locked concepts. */
export function unmetHardPrerequisites(concept: ConceptProgress) {
  return concept.prerequisites.filter(
    (prerequisite) => prerequisite.edge_type === "hard" && !prerequisite.mastered,
  );
}

export function formatCurriculumMinutes(total: number): string {
  if (!Number.isFinite(total) || total <= 0) return "—";
  const hours = Math.floor(total / 60);
  const minutes = Math.round(total % 60);
  if (hours > 0 && minutes > 0) return `${hours} h ${minutes} min`;
  if (hours > 0) return `${hours} h`;
  return `${minutes} min`;
}

export function masteryPercent(summary: ProgressSummary): number {
  if (summary.total_concepts <= 0) return 0;
  return (summary.mastered_count / summary.total_concepts) * 100;
}
