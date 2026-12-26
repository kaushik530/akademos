import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowRight, CheckCircle2, CircleHelp, RotateCcw } from "lucide-react";
import { api, errorMessage } from "../../services/api";
import type {
  AssessmentQuestion,
  LessonCompletion,
  LessonProgress,
  LessonSection,
  SubmitAssessmentResponse,
} from "../../types";
import "./LessonActivity.css";

type ActivitySection = Extract<LessonSection, { type: "guided_activity" }>;
type Phase = "idle" | "loading" | "question" | "saving" | "feedback" | "ready" | "error" | "complete";
type ErrorStage = "progress" | "question" | "submission" | "completion";

function newRequestId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  throw new Error("This browser cannot create a secure submission ID. Update your browser and try again.");
}

function activityLabel(purpose: ActivitySection["purpose"]): string {
  return purpose === "guided" ? "GUIDED PRACTICE" : "FRESH REASSESSMENT";
}

export function LessonActivity({ kcId, section }: { kcId: string; section: ActivitySection }) {
  const [phase, setPhase] = useState<Phase>("loading");
  const [answeredIds, setAnsweredIds] = useState<string[]>([]);
  const [question, setQuestion] = useState<AssessmentQuestion | null>(null);
  const [questionIndex, setQuestionIndex] = useState(0);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [typedAnswer, setTypedAnswer] = useState("");
  const [result, setResult] = useState<SubmitAssessmentResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [errorStage, setErrorStage] = useState<ErrorStage>("progress");
  const [retrySubmission, setRetrySubmission] = useState(false);
  const requestIdRef = useRef<string | null>(null);
  const submittedAnswerRef = useRef<string | null>(null);

  const progressUrl = `/api/lessons/${encodeURIComponent(kcId)}/progress`;

  const loadProgress = useCallback(async () => {
    setError(null);
    try {
      const data = await api.get<LessonProgress>(progressUrl);
      setAnsweredIds(data.answered_question_ids);
      if (data.completed_activity_ids.includes(section.id)) setPhase("complete");
      else if (section.question_ids.every((id) => data.answered_question_ids.includes(id))) setPhase("ready");
      else setPhase("idle");
    } catch (loadError) {
      setErrorStage("progress");
      setError(errorMessage(loadError));
      setPhase("error");
    }
  }, [progressUrl, section.id, section.question_ids]);

  useEffect(() => {
    void loadProgress();
  }, [loadProgress]);

  const nextUnansweredIndex = (knownAnswered: string[]) =>
    section.question_ids.findIndex((id) => !knownAnswered.includes(id));

  const loadNextQuestion = useCallback(async (knownAnswered = answeredIds) => {
    const nextIndex = nextUnansweredIndex(knownAnswered);
    if (nextIndex < 0) {
      setPhase("ready");
      return;
    }
    setPhase("loading");
    setError(null);
    try {
      const data = await api.get<AssessmentQuestion>(
        `/api/lessons/${encodeURIComponent(kcId)}/activities/${encodeURIComponent(section.id)}/questions/${encodeURIComponent(section.question_ids[nextIndex])}`,
      );
      setQuestion(data);
      setQuestionIndex(nextIndex);
      setSelectedId(null);
      setTypedAnswer("");
      setResult(null);
      setRetrySubmission(false);
      requestIdRef.current = null;
      submittedAnswerRef.current = null;
      setPhase("question");
    } catch (loadError) {
      setErrorStage("question");
      setError(errorMessage(loadError));
      setPhase("error");
    }
  }, [answeredIds, kcId, section.id, section.question_ids]);

  const completeActivity = useCallback(async () => {
    setPhase("saving");
    setError(null);
    try {
      await api.post<LessonCompletion>(
        `/api/lessons/${encodeURIComponent(kcId)}/completion`,
        { activity_id: section.id },
      );
      setPhase("complete");
    } catch (completionError) {
      setErrorStage("completion");
      setError(errorMessage(completionError));
      setPhase("error");
    }
  }, [kcId, section.id]);

  const submit = useCallback(async (answerOverride?: string) => {
    if (!question) return;
    const answer = (answerOverride ?? (question.format === "mcq" ? selectedId ?? "" : typedAnswer)).trim();
    if (!answer) {
      setError(question.format === "mcq" ? "Choose an option first." : "Enter an answer first.");
      return;
    }
    const requestId = requestIdRef.current ?? newRequestId();
    requestIdRef.current = requestId;
    submittedAnswerRef.current = answer;
    setPhase("saving");
    setError(null);
    try {
      const data = await api.post<SubmitAssessmentResponse>("/api/assessments/submit", {
        question_id: question.id,
        answer,
        request_id: requestId,
      });
      const nextAnswered = [...new Set([...answeredIds, question.id])];
      setAnsweredIds(nextAnswered);
      setResult(data);
      requestIdRef.current = null;
      submittedAnswerRef.current = null;
      setRetrySubmission(false);
      setPhase("feedback");
    } catch (submitError) {
      setErrorStage("submission");
      setRetrySubmission(true);
      setError(errorMessage(submitError));
      setPhase("question");
    }
  }, [answeredIds, question, selectedId, typedAnswer]);

  const continueActivity = () => {
    if (nextUnansweredIndex(answeredIds) < 0) void completeActivity();
    else void loadNextQuestion(answeredIds);
  };

  const activityAnsweredCount = section.question_ids.filter((id) => answeredIds.includes(id)).length;
  const remaining = section.question_ids.length - activityAnsweredCount;

  return (
    <section className="lesson-activity" id={section.id} aria-labelledby={`${section.id}-heading`}>
      <div className="lesson-activity-heading">
        <span className="lesson-section-kicker">{activityLabel(section.purpose)}</span>
        <span className="lesson-activity-count">{section.question_ids.length} {section.question_ids.length === 1 ? "question" : "questions"}</span>
      </div>
      <h2 id={`${section.id}-heading`}>{section.heading}</h2>
      <p className="lesson-activity-instruction">{section.instruction}</p>

      {phase === "idle" && (
        <div className="lesson-activity-start">
          {activityAnsweredCount > 0 && <span>{activityAnsweredCount} of {section.question_ids.length} answered · your progress is saved</span>}
          <button type="button" className="lesson-activity-primary" onClick={() => void loadNextQuestion()}>
            {activityAnsweredCount > 0 ? "Continue activity" : section.purpose === "guided" ? "Start guided practice" : "Start reassessment"}
            <ArrowRight size={15} />
          </button>
        </div>
      )}

      {(phase === "loading" || phase === "saving") && (
        <p className="lesson-activity-status" role="status">{phase === "loading" ? "Loading the next step…" : "Saving your progress…"}</p>
      )}

      {phase === "error" && (
        <div className="lesson-activity-error" role="alert">
          <p>{error ?? "Something went wrong."}</p>
          <button type="button" className="lesson-activity-secondary" onClick={() => {
            if (errorStage === "progress") void loadProgress();
            else if (errorStage === "completion") void completeActivity();
            else if (errorStage === "submission" && submittedAnswerRef.current) void submit(submittedAnswerRef.current);
            else void loadNextQuestion();
          }}>
            <RotateCcw size={14} /> Try again
          </button>
        </div>
      )}

      {phase === "question" && question && (
        <div className="lesson-activity-question">
          <div className="lesson-activity-progress" aria-label={`Question ${questionIndex + 1} of ${section.question_ids.length}`}>
            <span>STEP {questionIndex + 1} / {section.question_ids.length}</span>
            <span>{remaining} remaining</span>
          </div>
          <h3>{question.stem}</h3>
          {question.format === "mcq" ? (
            <div className="lesson-activity-options" role="group" aria-label="Answer options">
              {(question.options ?? []).map((option, index) => (
                <button key={option.id} type="button" className={selectedId === option.id ? "is-selected" : ""}
                  aria-pressed={selectedId === option.id} disabled={retrySubmission}
                  onClick={() => { setSelectedId(option.id); setError(null); }}>
                  <span>{String.fromCharCode(65 + index)}</span>{option.text}
                </button>
              ))}
            </div>
          ) : (
            <label className="lesson-activity-typed">
              <span>Your answer</span>
              <input value={typedAnswer} disabled={retrySubmission} onChange={(event) => { setTypedAnswer(event.target.value); setError(null); }}
                onKeyDown={(event) => { if (event.key === "Enter") { event.preventDefault(); void submit(); } }}
                placeholder="Type your answer" autoComplete="off" />
            </label>
          )}
          {error && <p className="lesson-activity-error-text" role="alert">{error}</p>}
          <button type="button" className="lesson-activity-primary" disabled={!retrySubmission && (question.format === "mcq" ? !selectedId : !typedAnswer.trim())}
            onClick={() => void submit(retrySubmission ? submittedAnswerRef.current ?? undefined : undefined)}>
            {retrySubmission ? "Retry submission" : "Submit answer"}<ArrowRight size={15} />
          </button>
          {retrySubmission && <button type="button" className="lesson-activity-text-button" onClick={() => { requestIdRef.current = null; submittedAnswerRef.current = null; setRetrySubmission(false); setError(null); }}>
            Change answer
          </button>}
        </div>
      )}

      {phase === "feedback" && result && (
        <div className={`lesson-activity-feedback ${result.correct ? "is-correct" : "is-incorrect"}`} aria-live="polite">
          <div className="lesson-activity-verdict">
            {result.correct ? <CheckCircle2 size={17} /> : <CircleHelp size={17} />}
            <strong>{result.correct ? "That's correct" : "Not quite"}</strong>
          </div>
          {!result.correct && result.misconception_feedback && (
            <div className="lesson-activity-misconception">
              <strong>Why that choice is tempting</strong>
              <p>{result.misconception_feedback}</p>
            </div>
          )}
          <div className="lesson-activity-explanation">
            <strong>Reason it through</strong>
            <p>{result.explanation}</p>
          </div>
          <button type="button" className="lesson-activity-primary" onClick={continueActivity}>
            {nextUnansweredIndex(answeredIds) < 0 ? "Finish activity" : "Next question"}<ArrowRight size={15} />
          </button>
        </div>
      )}

      {phase === "ready" && (
        <div className="lesson-activity-start">
          <span>All questions have been answered. Finish to save this activity as complete.</span>
          <button type="button" className="lesson-activity-primary" onClick={() => void completeActivity()}>
            Finish activity <CheckCircle2 size={15} />
          </button>
        </div>
      )}

      {phase === "complete" && (
        <div className="lesson-activity-complete" role="status">
          <CheckCircle2 size={18} />
          <div><strong>Activity completed</strong><p>Your answers and activity completion are saved separately.</p></div>
        </div>
      )}
    </section>
  );
}

export function LessonCompletionControl({ kcId }: { kcId: string }) {
  const [completed, setCompleted] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const progress = await api.get<LessonProgress>(`/api/lessons/${encodeURIComponent(kcId)}/progress`);
      setCompleted(progress.lesson_completed);
    } catch (loadError) {
      setError(errorMessage(loadError));
    } finally {
      setLoading(false);
    }
  }, [kcId]);

  useEffect(() => { void load(); }, [load]);

  const complete = async () => {
    setLoading(true);
    setError(null);
    try {
      await api.post<LessonCompletion>(`/api/lessons/${encodeURIComponent(kcId)}/completion`, { activity_id: "lesson" });
      setCompleted(true);
    } catch (completionError) {
      setError(errorMessage(completionError));
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="lesson-completion-control" aria-labelledby="lesson-completion-heading">
      <div><span className="lesson-section-kicker">YOUR READING PROGRESS</span>
        <h2 id="lesson-completion-heading">Finished with this lesson?</h2>
        <p>This records that you have finished reading. It does not mean you have mastered the concept.</p>
      </div>
      {completed ? <span className="lesson-completion-saved"><CheckCircle2 size={16} /> Lesson completed</span>
        : <button type="button" className="lesson-activity-primary" disabled={loading} onClick={() => void complete()}>
            {loading ? "Loading…" : "Mark lesson complete"}<CheckCircle2 size={15} />
          </button>}
      {error && <p className="lesson-activity-error-text" role="alert">{error} <button type="button" className="lesson-activity-text-button" onClick={() => void load()}>Retry</button></p>}
    </section>
  );
}
