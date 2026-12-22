import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowRight, BrainCircuit, CheckCircle2, XCircle } from "lucide-react";
import { useNavigate } from "react-router-dom";
import MasteryLabel from "../components/ui/MasteryLabel";
import StatusPanel from "../components/ui/StatusPanel";
import { api, ApiError, errorMessage } from "../services/api";
import type {
  AssessmentQuestion,
  AssessmentQuestionResponse,
  SubmitAssessmentResponse,
} from "../types";

type Phase = "loading" | "question" | "saving" | "feedback" | "done" | "error";

const KIND_LABELS: Record<string, string> = {
  diagnostic: "Diagnostic",
  guided: "Guided practice",
  reassess: "Reassessment",
};

/** One request ID per submission attempt; retries reuse it. */
function createRequestId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  // Fallback UUID v4 for browsers without crypto.randomUUID.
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

export default function Assessment() {
  const navigate = useNavigate();

  const [phase, setPhase] = useState<Phase>("loading");
  const [question, setQuestion] = useState<AssessmentQuestion | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [typedAnswer, setTypedAnswer] = useState("");
  const [result, setResult] = useState<SubmitAssessmentResponse | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [pendingRetry, setPendingRetry] = useState(false);
  const [answeredCount, setAnsweredCount] = useState(0);

  const submittingRef = useRef(false);
  const requestIdRef = useRef<string | null>(null);
  const submittedAnswerRef = useRef<string | null>(null);

  const loadQuestion = useCallback(async () => {
    setPhase("loading");
    setLoadError(null);
    setSubmitError(null);
    setPendingRetry(false);
    requestIdRef.current = null;
    submittedAnswerRef.current = null;

    try {
      const data = await api.get<AssessmentQuestionResponse>("/api/assessments");
      if (data.done || !data.question) {
        setQuestion(null);
        setResult(null);
        setPhase("done");
        return;
      }
      setQuestion(data.question);
      setSelectedId(null);
      setTypedAnswer("");
      setResult(null);
      setPhase("question");
    } catch (error) {
      setLoadError(errorMessage(error));
      setPhase("error");
    }
  }, []);

  useEffect(() => {
    void loadQuestion();
  }, [loadQuestion]);

  const submit = useCallback(
    async (answerOverride?: string) => {
      if (!question || submittingRef.current) return;

      const hasOptions = question.format === "mcq" && Array.isArray(question.options);
      const answer = (answerOverride ?? (hasOptions ? (selectedId ?? "") : typedAnswer)).trim();

      if (!answer) {
        setSubmitError(
          hasOptions
            ? "Choose one option before submitting."
            : "Type your answer before submitting.",
        );
        return;
      }

      submittingRef.current = true;
      setSubmitError(null);
      setNotice(null);
      setPendingRetry(false);

      // Reuse the existing ID for a retry of the same attempt; otherwise this
      // is a new submission and gets a fresh UUID.
      const requestId = requestIdRef.current ?? createRequestId();
      requestIdRef.current = requestId;
      submittedAnswerRef.current = answer;
      setPhase("saving");

      try {
        const data = await api.post<SubmitAssessmentResponse>("/api/assessments/submit", {
          question_id: question.id,
          answer,
          request_id: requestId,
        });

        setResult(data);
        setAnsweredCount((count) => count + 1);
        requestIdRef.current = null;
        submittedAnswerRef.current = null;
        setPhase("feedback");
      } catch (error) {
        if (error instanceof ApiError && error.status === 409) {
          // The server already recorded this answer (or rejected a conflicting
          // payload). Resynchronise instead of inventing a result.
          requestIdRef.current = null;
          submittedAnswerRef.current = null;
          const message = error.message;
          await loadQuestion();
          setNotice(`${message} The next question was loaded.`);
          return;
        }

        // Keep the same request ID and answer snapshot so a retry is the same
        // attempt and can never create a second response.
        setPendingRetry(true);
        setSubmitError(errorMessage(error));
        setPhase("question");
      } finally {
        submittingRef.current = false;
      }
    },
    [question, selectedId, typedAnswer, loadQuestion],
  );

  const changeAnswer = () => {
    requestIdRef.current = null;
    submittedAnswerRef.current = null;
    setPendingRetry(false);
    setSubmitError(null);
  };

  const hasOptions = question?.format === "mcq" && Array.isArray(question.options);
  const hasAnswer = hasOptions ? selectedId !== null : typedAnswer.trim().length > 0;
  const showInvestigationAction =
    result !== null &&
    result.correct === false &&
    (result.label === "needs_practice" || result.label === "unclear") &&
    Boolean(question?.primary_kc);

  if (phase === "done") {
    return (
      <div className="assessment-result">
        <div className="result-mark">
          <CheckCircle2 size={28} />
        </div>
        <span className="eyebrow">ASSESSMENT COMPLETE</span>
        <h1>You have answered every validated question.</h1>
        <p>
          Your answers and mastery labels are stored with your account. Diagnosis,
          recommendations and the roadmap arrive in a later milestone.
        </p>
        {notice && <p className="assessment-note">{notice}</p>}
        <div className="result-actions">
          <button className="primary-btn" onClick={() => navigate("/dashboard")}>
            Back to overview <ArrowRight size={15} />
          </button>
          <button className="secondary-btn" onClick={() => void loadQuestion()}>
            Check for new questions
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="assessment">
      <header className="assessment-head">
        <div className="logo">
          <span className="logo-mark">A</span>
          <span>
            akadem<span className="logo-accent">o</span>s
          </span>
        </div>
        <span>
          {phase === "feedback" ? "Feedback" : `Question ${answeredCount + 1}`}
        </span>
      </header>

      <main>
        <div className="assessment-kicker">
          <BrainCircuit size={18} /> ADAPTIVE ASSESSMENT
        </div>

        {phase === "loading" && (
          <StatusPanel
            variant="loading"
            title="Loading your next question…"
            message="Questions are selected by the Akademos API, not by the browser."
          />
        )}

        {phase === "error" && (
          <StatusPanel
            variant="error"
            title="Could not load a question"
            message={loadError ?? "The Akademos API did not return a question."}
            action={
              <button className="primary-btn" onClick={() => void loadQuestion()}>
                Try again
              </button>
            }
          />
        )}

        {phase === "saving" && (
          <StatusPanel
            variant="loading"
            title="Checking your answer…"
            message="Grading happens on the server."
          />
        )}

        {phase === "question" && question && (
          <>
            <div className="question-meta">
              <span className="question-tag">{KIND_LABELS[question.kind] ?? question.kind}</span>
              <span className="question-tag">KC · {question.primary_kc}</span>
            </div>

            <h1>{question.stem}</h1>

            {notice && <p className="assessment-note">{notice}</p>}

            {hasOptions ? (
              <div className="answer-list">
                {(question.options ?? []).map((option, index) => (
                  <button
                    key={option.id}
                    type="button"
                    className={`answer ${selectedId === option.id ? "selected" : ""}`}
                    aria-pressed={selectedId === option.id}
                    disabled={pendingRetry}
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
              <div className="typed-answer">
                <label htmlFor="typed-answer-answer">Your answer</label>
                <input
                  id="typed-answer-answer"
                  type="text"
                  value={typedAnswer}
                  disabled={pendingRetry}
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
              <div className="assessment-error" role="alert">
                {submitError}
              </div>
            )}

            <div className="answer-actions">
              <button
                className="primary-btn"
                disabled={pendingRetry ? false : !hasAnswer}
                onClick={() => void submit(pendingRetry ? submittedAnswerRef.current ?? undefined : undefined)}
              >
                {pendingRetry ? "Try again" : "Submit answer"} <ArrowRight size={15} />
              </button>
              {pendingRetry && (
                <button className="secondary-btn" onClick={changeAnswer} type="button">
                  Change answer
                </button>
              )}
            </div>
          </>
        )}

        {phase === "feedback" && result && (
          <div className="feedback-card">
            <div className="feedback-head">
              <div className={`feedback-verdict ${result.correct ? "correct" : "incorrect"}`}>
                {result.correct ? <CheckCircle2 size={18} /> : <XCircle size={18} />}
                <strong>{result.correct ? "Correct" : "Not quite"}</strong>
              </div>
              <MasteryLabel
                label={result.label}
                prefix={question ? `MASTERY · ${question.primary_kc}` : "MASTERY"}
              />
            </div>

            <div className="feedback-block">
              <span className="micro">EXPLANATION</span>
              <p>{result.explanation}</p>
            </div>

            {showInvestigationAction && question && (
              <div className="feedback-block">
                <p>
                  You can optionally explore whether difficulties with earlier topics may be
                  contributing, without assuming a root cause has been confirmed.
                </p>
                <button
                  className="secondary-btn"
                  type="button"
                  onClick={() =>
                    navigate(
                      `/knowledge-graph?investigate=${encodeURIComponent(question.primary_kc)}`,
                    )
                  }
                >
                  Explore possible prerequisite difficulties <ArrowRight size={15} />
                </button>
              </div>
            )}

            <div className="answer-actions">
              {result.next === "done" ? (
                <button className="primary-btn" onClick={() => setPhase("done")}>
                  Finish assessment <ArrowRight size={15} />
                </button>
              ) : (
                <button className="primary-btn" onClick={() => void loadQuestion()}>
                  Next question <ArrowRight size={15} />
                </button>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
