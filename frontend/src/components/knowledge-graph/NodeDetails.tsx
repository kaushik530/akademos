import Badge from "../ui/Badge";
import type { DiagnosisResponse, GraphKC, KnowledgeGraph } from "../../types";
import {
  findingStateDisplay,
  questionAvailability,
  questionAvailabilityDisplay,
} from "../../lib/diagnosis";

export default function NodeDetails({
  kc,
  graph,
  diagnosis,
  targetKc,
}: {
  kc: GraphKC | null;
  graph: KnowledgeGraph;
  diagnosis: DiagnosisResponse | null;
  targetKc: string | null;
}) {
  if (!kc) {
    return (
      <div className="kg-card">
        <span className="micro">About this topic</span>
        <p className="kg-muted">
          Select a concept to see what it covers and which topics connect to it.
        </p>
      </div>
    );
  }

  const kcsById = new Map(graph.kcs.map((item) => [item.id, item]));
  const nameOf = (id: string) => kcsById.get(id)?.name ?? "Related topic";
  const prerequisites = graph.edges.filter((edge) => edge.to === kc.id);
  const dependents = graph.edges.filter((edge) => edge.from === kc.id);

  const relevantDiagnosis =
    diagnosis && targetKc && diagnosis.target_kc === targetKc && kc.id !== targetKc
      ? diagnosis.findings.find((finding) => finding.kc_id === kc.id)
      : undefined;
  const availability = questionAvailability(relevantDiagnosis);
  const availabilityDisplay = questionAvailabilityDisplay(availability);

  return (
    <div className="kg-card kg-details">
      <div className="kg-card-head">
        <span className="micro">About this topic</span>
      </div>
      <h3>{kc.name}</h3>
      <p className="kg-muted">{kc.area}</p>
      <p>{kc.objective}</p>
      <p className="kg-muted">Difficulty {kc.difficulty}</p>

      <div className="kg-section">
        <span className="micro">What you should know first</span>
        {prerequisites.length === 0 ? (
          <p className="kg-muted">
            You can start here. No earlier topics are required in the current concept map.
          </p>
        ) : (
          <ul className="kg-inline-list">
            {prerequisites.map((edge) => (
              <li key={`${edge.from}-${edge.to}`}>
                <strong>{nameOf(edge.from)}</strong>{" "}
                <span className="kg-tag">
                  {edge.type === "hard" ? "Required background" : "Helpful background"}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="kg-section">
        <span className="micro">Topics that build on this</span>
        {dependents.length === 0 ? (
          <p className="kg-muted">No topics build on this one in the graph.</p>
        ) : (
          <ul className="kg-inline-list">
            {dependents.map((edge) => (
              <li key={`${edge.from}-${edge.to}`}>
                <strong>{nameOf(edge.to)}</strong>{" "}
                <span className="kg-tag">
                  {edge.type === "hard" ? "Depends on this" : "Helpful background"}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {diagnosis && kc.id !== targetKc && (
        <div className="kg-section">
          <span className="micro">Status in this diagnosis</span>
          {relevantDiagnosis ? (
            <>
              <div className="kg-evidence-row">
                <Badge
                  tone={findingStateDisplay(
                    relevantDiagnosis.state,
                    relevantDiagnosis.total_answers,
                  ).tone}
                >
                  {findingStateDisplay(
                    relevantDiagnosis.state,
                    relevantDiagnosis.total_answers,
                  ).text}
                </Badge>
              </div>
              <p className="kg-muted">
                {findingStateDisplay(
                  relevantDiagnosis.state,
                  relevantDiagnosis.total_answers,
                ).detail}
              </p>
              {availabilityDisplay && (
                <p className="kg-limit-note">{availabilityDisplay.text}</p>
              )}
            </>
          ) : (
            <p className="kg-muted">Not checked for this diagnosis.</p>
          )}
        </div>
      )}
    </div>
  );
}
