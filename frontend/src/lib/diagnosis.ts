import { api } from "../services/api";
import type {
  AssessmentQuestion,
  DiagnosisFinding,
  DiagnosisOutcome,
  DiagnosisResponse,
  FindingState,
  GraphEdge,
  GraphKC,
  KnowledgeGraph,
  SubmitAssessmentResponse,
} from "../types";

/* ------------------------------ */
/* API calls                        */
/* ------------------------------ */

export function fetchKnowledgeGraph(signal?: AbortSignal): Promise<KnowledgeGraph> {
  return api.get<KnowledgeGraph>("/api/knowledge-graph", { signal });
}

export function fetchDiagnosis(
  targetKc: string,
  signal?: AbortSignal,
): Promise<DiagnosisResponse> {
  return api.get<DiagnosisResponse>(`/api/diagnosis/${encodeURIComponent(targetKc)}`, {
    signal,
  });
}

/** Submit one diagnostic probe answer through the existing assessment endpoint. */
export function submitProbeAnswer(payload: {
  question_id: string;
  answer: string;
  request_id: string;
}): Promise<SubmitAssessmentResponse> {
  return api.post<SubmitAssessmentResponse>("/api/assessments/submit", payload);
}

/** One request ID per submission attempt; retries reuse it. */
export function createRequestId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  const bytes = new Uint8Array(16);
  if (typeof crypto !== "undefined" && typeof crypto.getRandomValues === "function") {
    crypto.getRandomValues(bytes);
  } else {
    for (let index = 0; index < bytes.length; index += 1) {
      bytes[index] = Math.floor(Math.random() * 256);
    }
  }
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0"));
  return [
    hex.slice(0, 4).join(""),
    hex.slice(4, 6).join(""),
    hex.slice(6, 8).join(""),
    hex.slice(8, 10).join(""),
    hex.slice(10, 16).join(""),
  ].join("-");
}

/* ------------------------------ */
/* Display metadata                 */
/* ------------------------------ */

export type DisplayTone = "neutral" | "good" | "warn" | "dark";

export type FindingStateDisplay = {
  text: string;
  short: string;
  detail: string;
  tone: DisplayTone;
};

export const FINDING_STATE_DISPLAY: Record<FindingState, FindingStateDisplay> = {
  confirmed: {
    text: "Needs practice",
    short: "Needs practice",
    detail: "A gap in this topic is confirmed by the evidence.",
    tone: "warn",
  },
  suspected: {
    text: "Possible difficulty",
    short: "Possible difficulty",
    detail: "The evidence suggests a possible gap, but it is not yet confirmed.",
    tone: "warn",
  },
  rejected: {
    text: "No gap detected",
    short: "No gap detected",
    detail: "No gap was detected in the current answers for this topic.",
    tone: "good",
  },
  inconclusive: {
    text: "Not enough evidence",
    short: "Not enough evidence",
    detail: "There is not enough evidence to decide whether there is a gap.",
    tone: "neutral",
  },
};

export const NOT_CHECKED_DISPLAY: FindingStateDisplay = {
  text: "Not checked for this diagnosis",
  short: "Not checked",
  detail: "This topic was not examined by the current diagnosis.",
  tone: "neutral",
};

export const UNASSESSED_DISPLAY: FindingStateDisplay = NOT_CHECKED_DISPLAY;

export function findingStateDisplay(
  state: FindingState | "unassessed",
  totalAnswers = 0,
): FindingStateDisplay {
  if (state === "unassessed") return NOT_CHECKED_DISPLAY;
  if (state === "inconclusive" && totalAnswers === 0) {
    return {
      text: "Not assessed yet",
      short: "Not assessed yet",
      detail: "There are no answers for this topic yet.",
      tone: "neutral",
    };
  }
  return FINDING_STATE_DISPLAY[state];
}

/**
 * The backend distinguishes a missing question bank from a bank whose
 * diagnostic questions have all been answered. Keep those states separate.
 */
export type QuestionAvailability = "empty" | "answered" | "unknown";

export function questionAvailability(
  finding: Pick<DiagnosisFinding, "reasons" | "total_answers"> | null | undefined,
): QuestionAvailability {
  if (!finding) return "unknown";
  if (finding.reasons.includes("all_probes_answered")) return "answered";
  if (finding.reasons.includes("bank_missing")) return "empty";
  return "unknown";
}

export function questionAvailabilityDisplay(
  availability: QuestionAvailability,
): { text: string; short: string; tone: DisplayTone } | null {
  if (availability === "empty") {
    return {
      text: "No diagnostic questions exist for this topic yet.",
      short: "No questions yet",
      tone: "neutral",
    };
  }
  if (availability === "answered") {
    return {
      text: "All diagnostic questions for this topic are answered.",
      short: "All questions answered",
      tone: "neutral",
    };
  }
  return null;
}

export function findingReasonText(
  reason: string,
  _finding: Pick<DiagnosisFinding, "reasons" | "total_answers">,
): string {
  return reasonText(reason);
}

export type OutcomeDisplay = {
  title: string;
  detail: string;
  tone: DisplayTone;
};

export const OUTCOME_DISPLAY: Record<DiagnosisOutcome, OutcomeDisplay> = {
  no_struggle: {
    title: "Your answers show no clear difficulty",
    detail: "Your answers look solid, so Akademos does not investigate earlier topics.",
    tone: "good",
  },
  insufficient_evidence: {
    title: "We need more information",
    detail: "",
    tone: "neutral",
  },
  root_gap_confirmed: {
    title: "We found a prerequisite topic that needs attention",
    detail: "",
    tone: "warn",
  },
  suspected_root: {
    title: "We found a possible prerequisite gap",
    detail: "",
    tone: "warn",
  },
  target_itself: {
    title: "Focus on this topic",
    detail: "",
    tone: "dark",
  },
};

function joinNames(names: string[]): string {
  if (names.length < 2) return names[0] ?? "";
  if (names.length === 2) return names.join(" and ");
  return names.slice(0, -1).join(", ") + ", and " + names[names.length - 1];
}

export function diagnosisOutcomeDetail(
  diagnosis: DiagnosisResponse,
  kcsById: Map<string, GraphKC>,
): string {
  const targetName = kcsById.get(diagnosis.target_kc)?.name ?? "this topic";
  const rootName = diagnosis.primary_root_kc
    ? kcsById.get(diagnosis.primary_root_kc)?.name ?? "an earlier topic"
    : null;
  const rootFinding = diagnosis.primary_root_kc
    ? diagnosis.findings.find((finding) => finding.kc_id === diagnosis.primary_root_kc)
    : undefined;
  const solidNames = diagnosis.findings
    .filter((finding) => finding.state === "rejected")
    .map((finding) => kcsById.get(finding.kc_id)?.name ?? "another earlier topic");

  switch (diagnosis.outcome) {
    case "no_struggle":
      return "Your answers look solid, so Akademos does not investigate earlier topics.";

    case "insufficient_evidence": {
      const targetEvidence = diagnosis.target_evidence;
      if (!targetEvidence || targetEvidence.total_answers === 0) {
        return "There are no answers for " + targetName + " yet. Answer questions about this topic before Akademos can assess your understanding.";
      }
      if (targetEvidence.total_answers === 1) {
        return "There is only one answer for " + targetName + " so far. One answer is not enough to assess the topic reliably. More answers are needed.";
      }

      const missingQuestionFinding = diagnosis.findings.find((finding) =>
        finding.reasons.includes("bank_missing"),
      );
      if (missingQuestionFinding) {
        const missingName =
          kcsById.get(missingQuestionFinding.kc_id)?.name ?? "this earlier topic";
        return "No assessment questions are available for " + missingName + " yet, so we cannot gather more evidence about that topic.";
      }

      const hasMissingEvidence = diagnosis.findings.some((finding) =>
        finding.reasons.some((reason) => reason === "missing_evidence" || reason === "no_answers"),
      );
      if (hasMissingEvidence) {
        return "Your current answers cannot confirm or rule out a gap in the earlier topics for " + targetName + ". Answer the recommended questions to gather more evidence.";
      }

      if (targetEvidence.correct_answers > 0 && targetEvidence.wrong_answers > 0) {
        return "The answers for " + targetName + " conflict, so we cannot confirm or reject an earlier-topic gap. Answer the recommended questions to add evidence.";
      }
      return "Your current answers do not give us enough evidence to confirm or rule out an earlier-topic gap for " + targetName + ". Answer the recommended questions to gather more evidence.";
    }

    case "root_gap_confirmed": {
      if (!rootName) {
        return "The evidence confirms a gap in an earlier topic required for " + targetName + ". The available results do not identify a single topic to focus on yet.";
      }
      const solidPhrase = solidNames.length > 0
        ? ", while " + joinNames(solidNames) + " look solid"
        : "";
      const rootPhrase = rootFinding
        ? "Your " + rootName + " results also show a knowledge gap" + solidPhrase + "."
        : "The evidence also identifies " + rootName + " as a topic that needs attention" + solidPhrase + ".";
      return "The evidence confirms a gap in a required earlier topic of " + targetName + ". " + rootPhrase + " Reviewing " + rootName + " is the most useful next step based on the evidence available.";
    }

    case "suspected_root":
      return "The evidence suggests a possible gap in " + (rootName ?? "an earlier topic") + ", but there is not enough evidence to confirm it yet.";

    case "target_itself":
      if (diagnosis.reasons.includes("no_prerequisites")) {
        return "Your answers suggest that " + targetName + " needs more practice. There are no earlier topics listed as prerequisites in the current concept map, so we cannot trace this difficulty to another concept. Focus on " + targetName + " itself.";
      }
      return "Your current answers suggest that your earlier topics are in good shape. Focus on practising " + targetName + ".";

    default:
      return "The diagnosis could not be displayed.";
  }
}

export function outcomeDisplay(outcome: DiagnosisOutcome): OutcomeDisplay {
  return OUTCOME_DISPLAY[outcome] ?? {
    title: "Diagnosis unavailable",
    detail: "The diagnosis could not be displayed.",
    tone: "neutral",
  };
}

const REASON_TEXT: Record<string, string> = {
  all_probes_answered: "All diagnostic questions for this topic are answered.",
  bank_missing: "No diagnostic questions exist for this topic yet.",
  conflicting_evidence: "The answers conflict, so they cannot confirm or reject a gap.",
  missing_evidence: "No answers exist for this topic yet.",
  no_answers: "No answers are recorded for this topic yet.",
  no_prerequisites: "This topic has no prerequisites.",
  single_correct: "There is only one correct answer so far.",
  single_incorrect: "There is one incorrect answer so far.",
  soft_prerequisite: "At least one link on this path is a helpful background prerequisite.",
  target_struggle: "The answers for this topic show struggle.",
  needs_practice: "The answers for this topic suggest it needs more practice.",
  looks_solid: "The answers for this topic look solid.",
  unclear_not_wrong_majority: "The answers are mixed without a wrong majority.",
  unclear_wrong_majority: "The answers are mixed, with more wrong answers than correct ones.",
  max_probes_per_kc: "The per-topic question limit is reached.",
  max_total_probes: "The total question limit is reached.",
};

/** Plain-language text for a reason code; unknown codes are never exposed. */
export function reasonText(reason: string): string {
  return REASON_TEXT[reason] ?? "More detail isn't available.";
}

export function hasBankMissing(reasons: string[]): boolean {
  return reasons.includes("bank_missing");
}

export function targetLabelText(
  label: string | null | undefined,
  totalAnswers = 0,
): string {
  switch (label) {
    case "no_evidence":
      if (totalAnswers === 0) return "Not assessed yet";
      if (totalAnswers === 1) return "More answers needed";
      return "No evidence yet";
    case "needs_practice":
      return "Needs practice";
    case "unclear":
      return "Not enough evidence";
    case "looks_solid":
      return "Looks solid";
    default:
      if (totalAnswers === 0) return "Not assessed yet";
      if (totalAnswers === 1) return "More answers needed";
      return "No evidence yet";
  }
}

/* ------------------------------ */
/* Graph layout helpers             */
/* ------------------------------ */

export type GraphPosition = { x: number; y: number; rank: number };

const NODE_WIDTH = 272;
const LAYER_GAP_X = 88;
const LAYER_GAP_Y = 225;

/**
 * Stable top-to-bottom longest-path layering over the validated prerequisite DAG.
 * A prerequisite always appears above the concept that depends on it. Concepts
 * at the same dependency depth share a row and retain canonical graph order.
 *
 * The graph is intentionally small (10 canonical concepts), so a deterministic
 * layered layout is easier to maintain than adding a runtime layout dependency.
 */
export function computeGraphLayout(kcs: GraphKC[], edges: GraphEdge[]): Record<string, GraphPosition> {
  const ids = new Set(kcs.map((kc) => kc.id));
  const validEdges = edges.filter((edge) => ids.has(edge.from) && ids.has(edge.to));

  const adjacency = new Map<string, string[]>();
  const incoming = new Map<string, string[]>();
  const indegree = new Map<string, number>();
  for (const kc of kcs) {
    adjacency.set(kc.id, []);
    incoming.set(kc.id, []);
    indegree.set(kc.id, 0);
  }
  for (const edge of validEdges) {
    adjacency.get(edge.from)!.push(edge.to);
    incoming.get(edge.to)!.push(edge.from);
    indegree.set(edge.to, (indegree.get(edge.to) ?? 0) + 1);
  }

  const rank = new Map<string, number>();
  for (const kc of kcs) rank.set(kc.id, 0);

  const queue = kcs.filter((kc) => (indegree.get(kc.id) ?? 0) === 0).map((kc) => kc.id);
  let visited = 0;
  while (queue.length > 0) {
    const current = queue.shift()!;
    visited += 1;
    const currentRank = rank.get(current) ?? 0;
    for (const next of adjacency.get(current) ?? []) {
      rank.set(next, Math.max(rank.get(next) ?? 0, currentRank + 1));
      const nextIndegree = (indegree.get(next) ?? 0) - 1;
      indegree.set(next, nextIndegree);
      if (nextIndegree === 0) queue.push(next);
    }
  }

  // Defensive fallback only; the backend rejects cyclic graphs before serving them.
  if (visited < kcs.length) {
    for (const kc of kcs) rank.set(kc.id, 0);
  }

  const layers = new Map<number, GraphKC[]>();
  for (const kc of kcs) {
    const level = rank.get(kc.id) ?? 0;
    const layer = layers.get(level) ?? [];
    layer.push(kc);
    layers.set(level, layer);
  }

  // Order each layer by the average position of its prerequisite nodes.
  // This barycenter pass reduces avoidable edge crossings while preserving
  // stable canonical order when two concepts have the same parent alignment.
  const canonicalOrder = new Map(kcs.map((kc, index) => [kc.id, index]));
  const orderIndex = new Map<string, number>();
  const positions: Record<string, GraphPosition> = {};
  for (const [level, unsortedLayer] of [...layers.entries()].sort((a, b) => a[0] - b[0])) {
    const barycenter = (kc: GraphKC): number => {
      const parents = incoming.get(kc.id) ?? [];
      if (parents.length === 0) return canonicalOrder.get(kc.id) ?? 0;
      return parents.reduce((sum, parentId) => sum + (orderIndex.get(parentId) ?? 0), 0) / parents.length;
    };
    const layer = [...unsortedLayer].sort((a, b) => {
      const difference = barycenter(a) - barycenter(b);
      return difference || (canonicalOrder.get(a.id) ?? 0) - (canonicalOrder.get(b.id) ?? 0);
    });
    const horizontalStep = NODE_WIDTH + LAYER_GAP_X;
    const centerOffset = ((layer.length - 1) * horizontalStep) / 2;
    layer.forEach((kc, index) => {
      orderIndex.set(kc.id, index);
      positions[kc.id] = {
        x: index * horizontalStep - centerOffset - NODE_WIDTH / 2,
        y: level * LAYER_GAP_Y,
        rank: level,
      };
    });
  }
  return positions;
}

/** Convert a target-to-KC path into prerequisite-direction edge pairs. */
export function pathToEdgePairs(path: string[]): Array<[string, string]> {
  const pairs: Array<[string, string]> = [];
  for (let index = path.length - 1; index > 0; index -= 1) {
    pairs.push([path[index], path[index - 1]]);
  }
  return pairs;
}

export function edgeKey(from: string, to: string): string {
  return `${from}->${to}`;
}

export function displayPath(path: string[]): string {
  return [...path].reverse().join(" → ");
}

