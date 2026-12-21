import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowRight, CheckCircle2, XCircle } from "lucide-react";
import MasteryLabel from "../ui/MasteryLabel";
import { ApiError, errorMessage } from "../../services/api";
import { createRequestId, submitProbeAnswer } from "../../lib/diagnosis";
import type { AssessmentQuestion, GraphKC, SubmitAssessmentResponse } from "../../types";

const KIND_LABELS: Record<string, string> = {
  diagnostic: "Understanding check",
  guided: "Guided practice",
  reassess: "Re-check",
};

type ProbeFeedback = {
  result: SubmitAssessmentResponse;
  kind: string;
};

export default function DiagnosticProbes({
  targetKc,
  probes,
  kcsById,
  onRefresh,
}: {
  targetKc: string;
  probes: AssessmentQuestion[];
  kcsById: Map<string, GraphKC>;
  onRefresh: () => Promise<void> | void;
}) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [typedAnswer, setTypedAnswer] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [pendingRetry, setPendingRetry] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<ProbeFeedback | null>(null);

  const submittingRef = useRef(false);
  const requestIdRef = useRef<string | null>(null);
  const answerSnapshotRef = useRef<string | null>(null);
  const activeProbe = probes[0] ?? null;

  // Reset the interaction when the learner changes the target.
  useEffect(() => {
    setSelectedId(null);
    setTypedAnswer("");
    setSubmitting(false);
    setPendingRetry(false);
    setSubmitError(null);
    setNotice(null);
    setFeedback(null);
    requestIdRef.current = null;
    answerSnapshotRef.current = null;
    submittingRef.current = false;
  }, [targetKc]);

  // Only the first server-recommended probe is shown. The next probe is
  // requested after submission so learners cannot reorder the investigation.
  useEffect(() => {
    setSelectedId(null);
    setTypedAnswer("");
    setPendingRetry(false);
    setSubmitError(null);
    requestIdRef.current = null;
    answerSnapshotRef.current = null;
  }, [activeProbe?.id]);

  const hasOptions =
    activeProbe?.format === "mcq" && Array.isArray(activeProbe.options);
  const hasAnswer = hasOptions
    ? selectedId !== null
    : typedAnswer.trim().length > 0;

  const submit = useCallback(
    async (answerOverride?: string) => {
      if (!activeProbe || submittingRef.current) return;

      const probeHasOptions =
        activeProbe.format === "mcq" && Array.isArray(activeProbe.options);
      const answer = (
        answerOverride ??
        (probeHasOptions ? (selectedId ?? "") : typedAnswer)
      ).trim();

      if (!answer) {
        setSubmitError(
          probeHasOptions
            ? "Choose an option before continuing."
            : "Enter an answer before continuing.",
        );
        return;
      }

      submittingRef.current = true;
      setSubmitting(true);
      setSubmitError(null);
      setNotice(null);
      setPendingRetry(false);

      const requestId = requestIdRef.current ?? createRequestId();
      requestIdRef.current = requestId;
      answerSnapshotRef.current = answer;

      try {
        const result = await submitProbeAnswer({
          question_id: activeProbe.id,
          answer,
          request_id: requestId,
        });

        requestIdRef.current = null;
        answerSnapshotRef.current = null;
        setFeedback({ result, kind: activeProbe.kind });
        await onRefresh();
      } catch (error) {
        if (error instanceof ApiError && error.status === 409) {
          requestIdRef.current = null;
          answerSnapshotRef.current = null;
          setPendingRetry(false);
          setNotice("Your latest answer could not be applied as a new response. The diagnosis has been refreshed.");
          await onRefresh();
        } else {
          setPendingRetry(true);
          setSubmitError(errorMessage(error));
        }
      } finally {
        submittingRef.current = false;
        setSubmitting(false);
      }
    },
    [activeProbe, selectedId, typedAnswer, onRefresh],
  );

  const changeAnswer = () => {
    requestIdRef.current = null;
    answerSnapshotRef.current = null;
    setPendingRetry(false);
    setSubmitError(null);
  };

  return (
    <div className="kg-probes">
      {feedback && (
        <div
          className={`kg-feedback ${feedback.result.correct ? "correct" : "incorrect"}`}
          role="status"
        >
          <div className="kg-feedback-head">
            <span className="kg-feedback-verdict">
              {feedback.result.correct ? (
                <CheckCircle2 size={17} />
              ) : (
                <XCircle size={17} />
              )}
              <strong>{feedback.result.correct ? "Correct" : "Not quite"}</strong>
            </span>
            <MasteryLabel
              label={feedback.result.label}
              prefix="Your current understanding"
              totalAnswers={1}
            />
          </div>
          <p className="kg-muted">{KIND_LABELS[feedback.kind] ?? "Answer recorded"}</p>
          <p>{feedback.result.explanation}</p>
        </div>
      )}

      {notice && <p className="kg-note" role="status">{notice}</p>}

      {activeProbe && (
        <div className="kg-probe active">
          <div className="kg-probe-head">
            <span className="kg-tag">{KIND_LABELS[activeProbe.kind] ?? "Understanding check"}</span>
            <span className="kg-muted">
              {kcsById.get(activeProbe.primary_kc)?.name ?? "Earlier topic"}
            </span>
          </div>
          <p className="kg-probe-stem">{activeProbe.stem}</p>

          <div className="kg-probe-body">
            {hasOptions ? (
              <div className="kg-options">
                {(activeProbe.options ?? []).map((option, index) => (
                  <button
                    key={option.id}
                    type="button"
                    className={`kg-option ${selectedId === option.id ? "selected" : ""}`}
                    aria-pressed={selectedId === option.id}
                    disabled={submitting || pendingRetry}
                    onClick={() => {
                      setSelectedId(option.id);
                      setSubmitError(null);
                    }}
                  >
                    <span>{String.fromCharCode(65 + index)}</span>
                    {option.text}
                  </button>
                ))}
              </div>
            ) : (
              <div className="kg-typed">
                <label htmlFor="diagnostic-answer">Your answer</label>
                <input
                  id="diagnostic-answer"
                  type="text"
                  value={typedAnswer}
                  disabled={submitting || pendingRetry}
                  placeholder="Type your answer"
                  autoComplete="off"
                  onChange={(event) => {
                    setTypedAnswer(event.target.value);
                    setSubmitError(null);
                  }}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") {
                      event.preventDefault();
                      void submit();
                    }
                  }}
                />
              </div>
            )}

            {submitError && (
              <div className="assessment-error kg-submit-error" role="alert">
                {submitError}
              </div>
            )}

            <div className="answer-actions">
              <button
                type="button"
                className="primary-btn"
                disabled={submitting || (!pendingRetry && !hasAnswer)}
                onClick={() =>
                  void submit(
                    pendingRetry
                      ? (answerSnapshotRef.current ?? undefined)
                      : undefined,
                  )
                }
              >
                {submitting ? "Checking…" : pendingRetry ? "Try again" : "Submit answer"}
                {" "}<ArrowRight size={15} />
              </button>
              {pendingRetry && (
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={changeAnswer}
                >
                  Change answer
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {!activeProbe && (
        <p className="kg-muted">
          There are no further questions recommended for this diagnosis.
        </p>
      )}
    </div>
  );
}
