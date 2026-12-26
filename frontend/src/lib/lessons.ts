import { api } from "../services/api";
import type { LessonAvailability } from "../types";

/** Fetch the authenticated learner's published lesson or availability state. */
export function fetchLesson(
  kcId: string,
  signal?: AbortSignal,
): Promise<LessonAvailability> {
  return api.get<LessonAvailability>(`/api/lessons/${encodeURIComponent(kcId)}`, {
    signal,
  });
}
