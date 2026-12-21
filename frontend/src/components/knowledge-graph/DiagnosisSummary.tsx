import Badge from "../ui/Badge";
import MasteryLabel from "../ui/MasteryLabel";
import type { DiagnosisResponse, GraphKC } from "../../types";
import {
  diagnosisOutcomeDetail,
  findingReasonText,
  findingStateDisplay,
  outcomeDisplay,
  reasonText,
} from "../../lib/diagnosis";

function kcName(kcId: string, kcsById: Map<string, GraphKC>): string {
  return kcsById.get(kcId)?.name ?? "Earlier topic";
}

function displayNamedPath(path: string[], kcsById: Map<string, GraphKC>): string {
  return [...path].reverse().map((id) => kcName(id, kcsById)).join(" → ");
}

function nextFocusText(
  diagnosis: DiagnosisResponse,
  kcsById: Map<string, GraphKC>,
): string | null {
  if (diagnosis.primary_root_kc) {
    const name = kcName(diagnosis.primary_root_kc, kcsById);
    const finding = diagnosis.findings.find(
      (item) => item.kc_id === diagnosis.primary_root_kc,
    );
    if (finding?.state === "confirmed") {
      return "Practise " + name + " before returning to the target topic.";
    }
    return "Check your understanding of " + name + " with the recommended questions before deciding what to practise.";
  }

  if (diagnosis.outcome === "target_itself") {
    return "Focus on practising " + kcName(diagnosis.target_kc, kcsById) + ".";
  }

  if (
    diagnosis.outcome === "insufficient_evidence" &&
    diagnosis.recommended_probes.length > 0
  ) {
    return "Answer the recommended questions to gather more evidence.";
  }

  return null;
}

export default function DiagnosisSummary({
  diagnosis,
  kcsById,
}: {
  diagnosis: DiagnosisResponse;
  kcsById: Map<string, GraphKC>;
}) {
  const outcome = outcomeDisplay(diagnosis.outcome);
  const evidence = diagnosis.target_evidence;
  const targetName = kcName(diagnosis.target_kc, kcsById);
  const nextFocus = nextFocusText(diagnosis, kcsById);

  let noFindingsMessage: string;
  if (diagnosis.reasons.includes("no_prerequisites")) {
    noFindingsMessage = "This topic has no prerequisites in the current concept map.";
  } else if (diagnosis.outcome === "no_struggle") {
    noFindingsMessage = "Earlier topics were not investigated because your answers show no clear difficulty.";
  } else if (diagnosis.outcome === "insufficient_evidence") {
    noFindingsMessage = "Earlier topics were not checked because there is not enough evidence about this topic yet.";
  } else {
    noFindingsMessage = "No earlier-topic findings are available for this diagnosis.";
  }

  return (
    <div className="kg-card kg-summary">
      <div className="kg-card-head">
        <span className="micro">Diagnosis for {targetName}</span>
      </div>

      <div className="kg-outcome">
        <Badge tone={outcome.tone}>{outcome.title}</Badge>
        <p>{diagnosisOutcomeDetail(diagnosis, kcsById)}</p>
      </div>

      <div className="kg-section">
        <span className="micro">Your assessment results</span>
        <div className="kg-evidence-row">
          <MasteryLabel
            label={evidence?.label ?? "no_evidence"}
            prefix="Your current understanding"
            totalAnswers={evidence?.total_answers}
          />
        </div>
        {evidence ? (
          <p className="kg-muted">
            Answers: {evidence.total_answers} · Correct: {evidence.correct_answers} · Wrong:{" "}
            {evidence.wrong_answers}
          </p>
        ) : (
          <p className="kg-muted">No answers are recorded for this topic yet.</p>
        )}
      </div>

      {diagnosis.reasons.length > 0 && (
        <div className="kg-section">
          <span className="micro">Why Akademos reached this conclusion</span>
          <ul className="kg-reasons">
            {diagnosis.reasons.map((reason) => (
              <li key={reason}>{reasonText(reason)}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="kg-section">
        <span className="micro">Earlier topics checked</span>
        {diagnosis.findings.length === 0 ? (
          <p className="kg-muted">{noFindingsMessage}</p>
        ) : (
          <ul className="kg-findings">
            {diagnosis.findings.map((finding) => {
              const display = findingStateDisplay(
                finding.state,
                finding.total_answers,
              );
              return (
                <li key={finding.kc_id} className={`kg-finding state-${finding.state}`}>
                  <div className="kg-finding-head">
                    <strong>{kcName(finding.kc_id, kcsById)}</strong>
                    <Badge tone={display.tone}>{display.text}</Badge>
                  </div>
                  <p className="kg-reason-list">{display.detail}</p>
                  <div className="kg-finding-meta">
                    <span>
                      {finding.distance === 1
                        ? "Direct prerequisite"
                        : `${finding.distance} steps away`}
                    </span>
                    {finding.is_soft_path && <span>Helpful background path</span>}
                    <span>
                      Answers: {finding.total_answers} · Correct: {finding.correct_answers} ·
                      Wrong: {finding.wrong_answers}
                    </span>
                  </div>
                  <p className="kg-path">
                    Path: {displayNamedPath(finding.path, kcsById)}
                  </p>
                  {finding.reasons.length > 0 && (
                    <p className="kg-reason-list">
                      {finding.reasons
                        .map((reason) => findingReasonText(reason, finding))
                        .join(" ")}
                    </p>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {nextFocus && (
        <div className="kg-section">
          <span className="micro">What to focus on next</span>
          <p className="kg-strong">{nextFocus}</p>
        </div>
      )}
    </div>
  );
}
