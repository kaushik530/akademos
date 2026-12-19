import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CheckCircle2, Clock, Compass, LockKeyhole, Sparkles } from "lucide-react";
import AppShell from "../components/layout/AppShell";
import ScopeToggle from "../components/curriculum/ScopeToggle";
import Badge from "../components/ui/Badge";
import MasteryLabel from "../components/ui/MasteryLabel";
import StatusPanel from "../components/ui/StatusPanel";
import {
  formatCurriculumMinutes,
  masteryStatusLabel,
  masteryStatusTone,
  moduleStatusLabel,
  moduleStatusTone,
  unmetHardPrerequisites,
} from "../lib/curriculum";
import { errorMessage } from "../services/api";
import { curriculumApi } from "../services/curriculum";
import type { ConceptProgress, CurriculumScope } from "../types";

function scopeSourceLabel(source: string): string {
  if (source === "preferences") return "your saved learning track";
  if (source === "query") return "the scope selected on this page";
  return "the default scope until you save a learning track";
}

function ConceptCard({ concept }: { concept: ConceptProgress }) {
  const unmet = unmetHardPrerequisites(concept);
  const status = concept.mastery_status;

  return (
    <Link
      to={`/learn/${concept.key}`}
      className={`roadmap-kc ${concept.is_next ? "is-next" : ""} ${concept.locked ? "is-locked" : ""}`}
    >
      <div className="roadmap-kc-main">
        <div className="roadmap-kc-title">
          <strong>{concept.name}</strong>
          {concept.is_next && <Badge tone="dark">Up next</Badge>}
          {status !== "not_started" && (
            <Badge tone={masteryStatusTone(status)}>{masteryStatusLabel(status)}</Badge>
          )}
          {concept.locked && (
            <span className="roadmap-lock">
              <LockKeyhole size={11} /> Locked
            </span>
          )}
        </div>
        <div className="roadmap-kc-meta">
          <span>{concept.target_depth_label}</span>
          <span>
            <Clock size={11} /> {concept.estimated_minutes} min
          </span>
          {status !== "not_started" && (
            <MasteryLabel label={concept.mastery_label} prefix="EVIDENCE" />
          )}
        </div>
        {unmet.length > 0 && (
          <p className="roadmap-kc-needs">
            Needs {unmet.map((item) => item.name).join(", ")}
          </p>
        )}
        {concept.eligible && status === "not_started" && !concept.is_next && (
          <p className="roadmap-kc-ready">Eligible to study now</p>
        )}
        {status === "weak" && concept.eligible && (
          <p className="roadmap-kc-ready">Ready for practice</p>
        )}
      </div>
    </Link>
  );
}

export default function Roadmap() {
  const [scopeOverride, setScopeOverride] = useState<CurriculumScope | null>(null);

  const progressQuery = useQuery({
    queryKey: ["curriculum", "progress", scopeOverride],
    queryFn: () => curriculumApi.progress(scopeOverride),
  });

  const progress = progressQuery.data;
  const effectiveScope = progress?.scope ?? scopeOverride ?? null;

  const defaultOpenModules = useMemo(() => {
    if (!progress) return new Set<string>();
    const open = new Set<string>();
    for (const module of progress.modules) {
      if (module.has_next || module.summary.started_count > 0) open.add(module.key);
    }
    if (open.size === 0) open.add(progress.modules[0]?.key ?? "");
    return open;
  }, [progress]);

  return (
    <AppShell title="Roadmap" eyebrow="ADAPTIVE PATH">
      <div className="roadmap-summary">
        <div>
          <h2>Your curriculum roadmap</h2>
          <p>
            {progress
              ? `${progress.modules.length} modules in ${progress.scope === "fundamentals" ? "Fundamentals" : "Interview ready"} · ${progress.summary.total_concepts} concepts · ordered by prerequisites and mastery evidence.`
              : "The hierarchy and adaptive recommendation come from the Akademos curriculum API."}
          </p>
        </div>
        <div className="roadmap-summary-right">
          <ScopeToggle
            value={effectiveScope}
            onChange={setScopeOverride}
            disabled={progressQuery.isFetching}
          />
          {progress && (
            <span className="roadmap-scope-source">
              Scope from {scopeSourceLabel(progress.scope_source)}
            </span>
          )}
        </div>
      </div>

      {progressQuery.isLoading && (
        <StatusPanel
          variant="loading"
          title="Loading your roadmap…"
          message="Reading the curriculum hierarchy and applying your mastery evidence."
        />
      )}

      {progressQuery.isError && (
        <StatusPanel
          variant="error"
          title="Could not load your roadmap"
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

      {progress && (
        <>
          <div className="roadmap-summary-stats">
            <span>
              <CheckCircle2 size={13} /> {progress.summary.mastered_count} mastered
            </span>
            <span>{progress.summary.learning_count} learning</span>
            <span>{progress.summary.weak_count} needs practice</span>
            <span>
              <LockKeyhole size={12} /> {progress.summary.locked_count} locked
            </span>
            <span>{progress.summary.eligible_count} eligible</span>
          </div>

          {progress.next_concept ? (
            <div className="adaptive-note">
              <div className="note-icon">
                <Compass size={16} />
              </div>
              <div>
                <strong>
                  Recommended next: {progress.next_concept.name}
                </strong>
                <span>
                  {progress.next_concept.reason_label} ·{" "}
                  {progress.next_concept.module_name} ·{" "}
                  {progress.next_concept.target_depth_label} ·{" "}
                  {progress.next_concept.estimated_minutes} min · unlocks{" "}
                  {progress.next_concept.unlocks_count} dependent
                  {progress.next_concept.unlocks_count === 1 ? "" : "s"}
                </span>
              </div>
              <Link
                to={`/learn/${progress.next_concept.key}`}
                className="primary-btn adaptive-note-action"
              >
                Study now <ArrowRight size={14} />
              </Link>
            </div>
          ) : (
            <div className="adaptive-note">
              <div className="note-icon">
                <Sparkles size={16} />
              </div>
              <div>
                <strong>No eligible concept right now</strong>
                <span>
                  Everything in this scope is mastered or waiting on an unmet
                  prerequisite.
                </span>
              </div>
            </div>
          )}

          {progress.weak_concepts.length > 0 && (
            <section className="panel roadmap-weak">
              <div className="panel-head">
                <div>
                  <span className="eyebrow">NEEDS PRACTICE</span>
                  <h3>Weak concepts from your evidence</h3>
                </div>
              </div>
              <div className="weak-list">
                {progress.weak_concepts.map((concept) => (
                  <Link
                    key={concept.key}
                    to={`/learn/${concept.key}`}
                    className="weak-item"
                  >
                    <div>
                      <strong>{concept.name}</strong>
                      <small>
                        {concept.target_depth_label} · {concept.evidence_count}{" "}
                        answers
                      </small>
                    </div>
                    <MasteryLabel label={concept.mastery_label} prefix="" />
                  </Link>
                ))}
              </div>
            </section>
          )}

          <div className="roadmap-modules">
            {progress.modules.map((module) => {
              const moduleSummary = module.summary;
              return (
                <section
                  className={`roadmap-module ${module.has_next ? "has-next" : ""}`}
                  key={module.key}
                >
                  <header className="roadmap-module-head">
                    <div className="roadmap-module-title">
                      <span className="micro">
                        MODULE {String(module.order_index + 1).padStart(2, "0")}
                      </span>
                      <div className="roadmap-module-name">
                        <h3>{module.name}</h3>
                        <Badge tone={moduleStatusTone(module.status)}>
                          {moduleStatusLabel(module.status)}
                        </Badge>
                        {module.has_next && <Badge tone="dark">Up next</Badge>}
                      </div>
                      <p>{module.description}</p>
                    </div>
                    <div className="roadmap-module-stats">
                      <strong>
                        {moduleSummary.mastered_count}/{moduleSummary.total_concepts}
                      </strong>
                      <span>mastered</span>
                      <small>
                        {formatCurriculumMinutes(
                          module.topics.reduce(
                            (total, topic) =>
                              total +
                              topic.subtopics.reduce(
                                (subtotal, subtopic) =>
                                  subtotal +
                                  subtopic.concepts.reduce(
                                    (sum, concept) => sum + concept.estimated_minutes,
                                    0,
                                  ),
                                0,
                              ),
                            0,
                          ),
                        )}
                      </small>
                    </div>
                  </header>

                  <div className="roadmap-topics">
                    {module.topics.map((topic) => {
                      const topicConcepts = topic.subtopics.flatMap(
                        (subtopic) => subtopic.concepts,
                      );
                      const topicStarted = topicConcepts.some(
                        (concept) => concept.mastery_status !== "not_started",
                      );
                      const topicUpNext = topicConcepts.some(
                        (concept) => concept.is_next,
                      );
                      const topicWeak = topicConcepts.some(
                        (concept) => concept.mastery_status === "weak",
                      );
                      return (
                        <details
                          className="roadmap-topic"
                          key={topic.key}
                          open={
                            topicUpNext ||
                            topicStarted ||
                            defaultOpenModules.has(module.key)
                          }
                        >
                          <summary>
                            <div>
                              <strong>{topic.name}</strong>
                              <span>{topic.description}</span>
                            </div>
                            <small>
                              {topic.subtopics.length} subtopics ·{" "}
                              {topicConcepts.length} concepts
                              {topicUpNext && " · up next"}
                              {topicWeak && " · needs practice"}
                            </small>
                          </summary>
                          <div className="roadmap-subtopics">
                            {topic.subtopics.map((subtopic) => (
                              <div className="roadmap-subtopic" key={subtopic.key}>
                                <div className="roadmap-subtopic-head">
                                  <span className="micro">{subtopic.name}</span>
                                  <span>{subtopic.description}</span>
                                </div>
                                <div className="roadmap-kcs">
                                  {subtopic.concepts.map((concept) => (
                                    <ConceptCard
                                      key={concept.key}
                                      concept={concept}
                                    />
                                  ))}
                                </div>
                              </div>
                            ))}
                          </div>
                        </details>
                      );
                    })}
                  </div>
                </section>
              );
            })}
          </div>
        </>
      )}
    </AppShell>
  );
}
