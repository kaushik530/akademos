import { useEffect, useMemo } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Clock,
  Layers,
  LockKeyhole,
  Target,
} from "lucide-react";
import AppShell from "../components/layout/AppShell";
import Badge from "../components/ui/Badge";
import MasteryLabel from "../components/ui/MasteryLabel";
import StatusPanel from "../components/ui/StatusPanel";
import {
  masteryStatusLabel,
  masteryStatusTone,
  progressConcepts,
  scopeLabel,
} from "../lib/curriculum";
import { ApiError, errorMessage } from "../services/api";
import { curriculumApi } from "../services/curriculum";
import type { ConceptProgress, CurriculumProgress } from "../types";

function findProgressConcept(
  progress: CurriculumProgress | undefined,
  key: string,
): ConceptProgress | undefined {
  if (!progress) return undefined;
  return progressConcepts(progress.modules).find((concept) => concept.key === key);
}

export default function Learn() {
  const { conceptId } = useParams();
  const navigate = useNavigate();
  const normalizedKey = conceptId?.trim().toUpperCase() || null;

  const progressQuery = useQuery({
    queryKey: ["curriculum", "progress", "default"],
    queryFn: () => curriculumApi.progress(),
  });

  const conceptQuery = useQuery({
    queryKey: ["curriculum", "concept", normalizedKey],
    queryFn: () => curriculumApi.concept(normalizedKey as string),
    enabled: Boolean(normalizedKey),
    retry: false,
  });

  const progress = progressQuery.data;

  // /learn without a concept key opens the learner's next eligible concept, or
  // the first concept in the current scope when nothing is eligible.
  useEffect(() => {
    if (normalizedKey || !progress) return;
    const target =
      progress.next_concept?.key ??
      progressConcepts(progress.modules).find(
        (concept) => concept.mastery_status !== "mastered",
      )?.key ??
      progressConcepts(progress.modules)[0]?.key;
    if (target) navigate(`/learn/${target}`, { replace: true });
  }, [normalizedKey, progress, navigate]);

  const concept = conceptQuery.data;
  const progressConcept = concept
    ? findProgressConcept(progress, concept.key)
    : undefined;

  const scopeIsAvailable = useMemo(() => {
    if (!concept || !progress) return true;
    return concept.scopes.includes(progress.scope);
  }, [concept, progress]);

  if (!normalizedKey) {
    return (
      <AppShell title="Learning session" eyebrow="CONCEPT CONTENT">
        {progressQuery.isLoading && (
          <StatusPanel
            variant="loading"
            title="Opening your next concept…"
            message="Reading your adaptive roadmap from the Akademos API."
          />
        )}
        {progressQuery.isError && (
          <StatusPanel
            variant="error"
            title="Could not load your learning plan"
            message={errorMessage(progressQuery.error)}
            action={
              <button
                type="button"
                className="primary-btn"
                onClick={() => void progressQuery.refetch()}
              >
                Try again
              </button>
            }
          />
        )}
        {progress && !progress.next_concept && progressConcepts(progress.modules).length === 0 && (
          <StatusPanel
            variant="empty"
            title="No concepts are available in this scope"
            message="Open the roadmap to review the curriculum hierarchy."
          />
        )}
      </AppShell>
    );
  }

  return (
    <AppShell title="Learning session" eyebrow="CONCEPT CONTENT">
      <div className="learn-topline">
        <Link to="/roadmap" className="panel-link">
          <ArrowLeft size={13} /> Back to roadmap
        </Link>
        {progress && (
          <span className="learn-scope-note">
            Current track: {scopeLabel(progress.scope)}
          </span>
        )}
      </div>

      {conceptQuery.isLoading && (
        <StatusPanel
          variant="loading"
          title="Loading concept details…"
          message="Reading the canonical curriculum entry from the Akademos API."
        />
      )}

      {conceptQuery.isError && (
        <StatusPanel
          variant={conceptQuery.error instanceof ApiError && conceptQuery.error.status === 404 ? "empty" : "error"}
          title={
            conceptQuery.error instanceof ApiError && conceptQuery.error.status === 404
              ? `Concept “${normalizedKey}” was not found`
              : "Could not load this concept"
          }
          message={
            conceptQuery.error instanceof ApiError && conceptQuery.error.status === 404
              ? "The concept key is not part of the canonical curriculum. Pick a concept from your roadmap or knowledge graph."
              : errorMessage(conceptQuery.error)
          }
          action={
            conceptQuery.error instanceof ApiError && conceptQuery.error.status === 404 ? (
              <Link to="/roadmap" className="primary-btn">
                Open roadmap <ArrowRight size={14} />
              </Link>
            ) : (
              <button
                type="button"
                className="primary-btn"
                onClick={() => void conceptQuery.refetch()}
              >
                Try again
              </button>
            )
          }
        />
      )}

      {concept && (
        <>
          {progress && !scopeIsAvailable && (
            <StatusPanel
              variant="info"
              title={`This concept is outside your saved ${scopeLabel(progress.scope)} track`}
              message="You can still read its description and objectives. Switch scope on the roadmap or knowledge graph to include it in your adaptive path."
            />
          )}

          <div className="learn-layout">
            <article className="learn-content">
              <div className="learn-breadcrumb">
                <span>{concept.module_name}</span>
                <i>/</i>
                <span>{concept.topic_name}</span>
                <i>/</i>
                <span>{concept.subtopic_name}</span>
              </div>

              <div className="learn-heading-row">
                <div>
                  <div className="session-meta">
                    <span>
                      <Layers size={12} /> {concept.module_name}
                    </span>
                    <span>
                      <Clock size={12} /> {concept.estimated_minutes} min
                    </span>
                    <span>
                      <Target size={12} /> Difficulty {concept.difficulty}
                    </span>
                  </div>
                  <h2>{concept.name}</h2>
                </div>
                {progressConcept && (
                  <div className="learn-status">
                    <Badge tone={masteryStatusTone(progressConcept.mastery_status)}>
                      {masteryStatusLabel(progressConcept.mastery_status)}
                    </Badge>
                    {progressConcept.is_next && <Badge tone="dark">Up next</Badge>}
                    {progressConcept.locked && (
                      <span className="roadmap-lock">
                        <LockKeyhole size={11} /> Locked
                      </span>
                    )}
                  </div>
                )}
              </div>

              <p className="lead">{concept.description}</p>

              <section className="lesson-block">
                <span className="eyebrow">LEARNING OBJECTIVES</span>
                <h3>What you should be able to do</h3>
                <ul className="learn-objectives">
                  {concept.objectives.map((objective) => (
                    <li key={objective}>
                      <CheckCircle2 size={14} />
                      <span>{objective}</span>
                    </li>
                  ))}
                </ul>
              </section>

              <section className="lesson-block">
                <span className="eyebrow">PROFICIENCY TARGETS</span>
                <h3>Target depth by scope</h3>
                <div className="learn-depths">
                  <div className="learn-depth">
                    <span className="micro">FUNDAMENTALS</span>
                    <strong>
                      {concept.fundamentals_target_label ?? "Not in Fundamentals"}
                    </strong>
                  </div>
                  <div className="learn-depth">
                    <span className="micro">INTERVIEW READY</span>
                    <strong>
                      {concept.interview_ready_target_label ??
                        "Not in Interview ready"}
                    </strong>
                  </div>
                </div>
                <p className="field-hint">
                  Target depths describe the expected level of performance for this
                  concept. They are separate from your mastery label, which comes
                  from assessment evidence.
                </p>
              </section>

              <section className="lesson-block">
                <span className="eyebrow">PREREQUISITES</span>
                <h3>What this concept builds on</h3>
                {concept.prerequisites.length === 0 ? (
                  <p>No prerequisites — this is a starting concept in the DAG.</p>
                ) : (
                  <ul className="learn-relations">
                    {concept.prerequisites.map((prerequisite) => {
                      const prereqProgress = findProgressConcept(
                        progress,
                        prerequisite.prerequisite_key,
                      );
                      return (
                        <li key={`${prerequisite.prerequisite_key}-${prerequisite.edge_type}`}>
                          <div className="learn-relation-head">
                            <Link
                              to={`/learn/${prerequisite.prerequisite_key}`}
                              className="learn-relation-link"
                            >
                              {prerequisite.name}
                            </Link>
                            <Badge
                              tone={prerequisite.edge_type === "hard" ? "dark" : "neutral"}
                            >
                              {prerequisite.edge_type}
                            </Badge>
                            {prereqProgress && (
                              <Badge
                                tone={masteryStatusTone(prereqProgress.mastery_status)}
                              >
                                {masteryStatusLabel(prereqProgress.mastery_status)}
                              </Badge>
                            )}
                          </div>
                          <p>{prerequisite.rationale}</p>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </section>

              <section className="lesson-block">
                <span className="eyebrow">UNLOCKS</span>
                <h3>Concepts this supports</h3>
                {concept.dependents.length === 0 ? (
                  <p>
                    No dependent concepts in the curriculum — this is a terminal
                    concept.
                  </p>
                ) : (
                  <ul className="learn-relations">
                    {concept.dependents.map((dependent) => (
                      <li key={`${dependent.concept_key}-${dependent.edge_type}`}>
                        <div className="learn-relation-head">
                          <Link
                            to={`/learn/${dependent.concept_key}`}
                            className="learn-relation-link"
                          >
                            {dependent.name}
                          </Link>
                          <Badge
                            tone={dependent.edge_type === "hard" ? "dark" : "neutral"}
                          >
                            {dependent.edge_type}
                          </Badge>
                          <span className="learn-relation-module">
                            {dependent.module_name}
                          </span>
                        </div>
                        <p>{dependent.rationale}</p>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <div className="learn-actions">
                <Link to="/roadmap" className="secondary-btn">
                  <ArrowLeft size={14} /> Roadmap
                </Link>
                <Link to="/assessment" className="primary-btn">
                  Check understanding <ArrowRight size={14} />
                </Link>
              </div>
            </article>

            <aside className="learn-side">
              <section className="learn-side-card">
                <span className="eyebrow">YOUR EVIDENCE</span>
                {progressConcept ? (
                  <>
                    <MasteryLabel label={progressConcept.mastery_label} />
                    <dl className="learn-stats">
                      <div>
                        <dt>Answers</dt>
                        <dd>{progressConcept.evidence_count}</dd>
                      </div>
                      <div>
                        <dt>Correct</dt>
                        <dd>{progressConcept.correct_answers}</dd>
                      </div>
                      <div>
                        <dt>Incorrect</dt>
                        <dd>{progressConcept.wrong_answers}</dd>
                      </div>
                    </dl>
                    <p className="field-hint">
                      {progressConcept.eligible
                        ? "Eligible to study now."
                        : progressConcept.locked
                          ? "Locked until its hard prerequisites show mastery."
                          : progressConcept.mastery_status === "mastered"
                            ? "Already mastered in this scope."
                            : "Not currently eligible."}
                    </p>
                  </>
                ) : (
                  <p className="field-hint">
                    {progress
                      ? `Not part of your current ${scopeLabel(progress.scope)} scope, or no evidence recorded yet.`
                      : "Progress is unavailable right now."}
                  </p>
                )}
              </section>

              <section className="learn-side-card">
                <span className="eyebrow">TARGET</span>
                <strong className="learn-side-strong">
                  {progressConcept?.target_depth_label ??
                    (concept.interview_ready_target_label ?? "—")}
                </strong>
                <p className="field-hint">
                  {progress ? `For your ${scopeLabel(progress.scope)} track` : "Target depth"}
                </p>
                <div className="learn-side-divider" />
                <span className="micro">STUDY TIME</span>
                <strong className="learn-side-strong">
                  {concept.estimated_minutes} min
                </strong>
              </section>
            </aside>
          </div>
        </>
      )}
    </AppShell>
  );
}
