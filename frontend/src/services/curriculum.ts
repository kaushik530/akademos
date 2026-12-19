import { api } from "./api";
import type {
  ConceptDetail,
  CurriculumGraph,
  CurriculumOverview,
  CurriculumProgress,
  CurriculumScope,
  ModuleDetail,
  ModuleListResponse,
} from "../types";

function withScope(path: string, scope?: CurriculumScope | null): string {
  return scope ? `${path}?scope=${encodeURIComponent(scope)}` : path;
}

/** Thin typed wrappers around the six Day 9 curriculum endpoints. */
export const curriculumApi = {
  overview(scope?: CurriculumScope | null): Promise<CurriculumOverview> {
    return api.get<CurriculumOverview>(withScope("/api/curriculum", scope));
  },
  modules(scope?: CurriculumScope | null): Promise<ModuleListResponse> {
    return api.get<ModuleListResponse>(withScope("/api/curriculum/modules", scope));
  },
  module(moduleKey: string, scope?: CurriculumScope | null): Promise<ModuleDetail> {
    return api.get<ModuleDetail>(
      withScope(`/api/curriculum/modules/${encodeURIComponent(moduleKey)}`, scope),
    );
  },
  concept(conceptKey: string, scope?: CurriculumScope | null): Promise<ConceptDetail> {
    return api.get<ConceptDetail>(
      withScope(`/api/curriculum/concepts/${encodeURIComponent(conceptKey)}`, scope),
    );
  },
  graph(scope?: CurriculumScope | null): Promise<CurriculumGraph> {
    return api.get<CurriculumGraph>(withScope("/api/curriculum/graph", scope));
  },
  progress(scope?: CurriculumScope | null): Promise<CurriculumProgress> {
    return api.get<CurriculumProgress>(withScope("/api/curriculum/progress", scope));
  },
};
