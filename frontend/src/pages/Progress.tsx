import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, LockKeyhole } from "lucide-react";
import AppShell from "../components/layout/AppShell";
import ScopeToggle from "../components/curriculum/ScopeToggle";
import Badge from "../components/ui/Badge";
import MasteryLabel from "../components/ui/MasteryLabel";
import ProgressBar from "../components/ui/ProgressBar";
import StatusPanel from "../components/ui/StatusPanel";
import {
  masteryPercent,
  masteryStatusTone,
  masteryStatusLabel,
  moduleStatusLabel,
  moduleStatusTone,
  scopeLabel,
} from "../lib/curriculum";
import { errorMessage } from "../services/api";
import { curriculumApi } from "../services/curriculum";
import type { CurriculumScope } from "../types";

function sourceNote(source: string): string {
  if (source === "preferences") return "from your saved learning track";
  if (source === "query") return "selected on this page";
  return "default until you save a learning track";
}

export default function Progress() {
  const [scopeOverride, setScopeOverride] = useState<CurriculumScope | null>(null);

  const progressQuery = useQuery({
    queryKey: ["curriculum", "progress", scopeOverride],
    queryFn: () => curriculumApi.progress(scopeOverride),
  });

  const progress = progressQuery.data;
  const effectiveScope = progress?.scope ?? scopeOverride ?? null;

  return (
    <AppShell title="Progress" eyebrow="MASTERY & RETENTION">
      <div className="welcome-row">
        <div>
          <h2>Concept mastery from your evidence</h2>
          <p>
            {progress
              ? `${scopeLabel(progress.scope)} scope · ${progress.summary.total_concepts} concepts across ${progress.modules.length} modules · scope ${sourceNote(progress.scope_source)}.`
              : "Mastery labels are read from your existing assessment evidence on the server."}
          </p>
        </div>
        <ScopeToggle
          value={effectiveScope}
          onChange={setScopeOverride}
          disabled={progressQuery.isFetching}
        />
      </div>

      {progressQuery.isLoading && (
        <StatusPanel
          variant="loading"
          title="Loading your progress…"
          message="Reading mastery labels and prerequisite eligibility from the Akademos API."
        />
      )}

      {progressQuery.isError && (
        <StatusPanel
          variant="error"
          title="Could not load your progress"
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
          <div className="metric-grid">
            <div className="metric">
              <span>Mastered</span>
              <strong>{progress.summary.mastered_count}</strong>
              <small>looks solid in assessment evidence</small>
            </div>
            <div className="metric">
              <span>Learning</span>
              <strong>{progress.summary.learning_count}</strong>
              <small>evidence is still forming</small>
            </div>
            <div className="metric">
              <span>Needs practice</span>
              <strong>{progress.summary.weak_count}</strong>
              <small>targeted practice recommended</small>
            </div>
            <div className="metric">
              <span>Locked</span>
              <strong>{progress.summary.locked_count}</strong>
              <small>{progress.summary.eligible_count} eligible · {progress.summary.not_started_count} not started</small>
            </div>
          </div>

          {progress.weak_concepts.length > 0 && (
            <section className="panel">
              <div className="panel-head">
                <div>
                  <span className="eyebrow">NEEDS PRACTICE</span>
                  <h3>Weak concepts in this scope</h3>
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
                        {concept.target_depth_label} · {concept.evidence_count} answers
                      </small>
                    </div>
                    <MasteryLabel label={concept.mastery_label} prefix="" />
                  </Link>
                ))}
              </div>
            </section>
          )}

          <section className="panel progress-modules-panel">
            <div className="panel-head">
              <div>
                <span className="eyebrow">MODULE MASTERY</span>
                <h3>Knowledge components by module</h3>
              </div>
              <Link to="/roadmap" className="panel-link">
                Open roadmap <ArrowRight size={13} />
              </Link>
            </div>
            <p className="panel-copy">
              Every label below is the server's canonical mastery label for that
              knowledge component. Expand a module to inspect individual concepts.
            </p>

            <div className="progress-modules">
              {progress.modules.map((module) => (
                <details
                  key={module.key}
                  className={`progress-module ${module.has_next ? "has-next" : ""}`}
                  open={
                    module.has_next ||
                    module.summary.started_count > 0 ||
                    module.order_index === 0
                  }
                >
                  <summary>
                    <div className="progress-module-name">
                      <span className="micro">
                        {String(module.order_index + 1).padStart(2, "0")}
                      </span>
                      <strong>{module.name}</strong>
                      <Badge tone={moduleStatusTone(module.status)}>
                        {moduleStatusLabel(module.status)}
                      </Badge>
                      {module.has_next && <Badge tone="dark">Up next</Badge>}
                    </div>
                    <div className="progress-module-bar">
                      <ProgressBar value={masteryPercent(module.summary)} thin />
                      <small>
                        {module.summary.mastered_count}/
                        {module.summary.total_concepts} mastered ·{" "}
                        {module.summary.learning_count} learning ·{" "}
                        {module.summary.weak_count} needs practice ·{" "}
                        {module.summary.locked_count} locked
                      </small>
                    </div>
                  </summary>

                  <div className="progress-module-body">
                    {module.topics.map((topic) => (
                      <div className="progress-topic" key={topic.key}>
                        <span className="micro">{topic.name}</span>
                        {topic.subtopics.map((subtopic) => (
                          <div className="progress-subtopic" key={subtopic.key}>
                            <span className="progress-subtopic-name">
                              {subtopic.name}
                            </span>
                            <div className="progress-kcs">
                              {subtopic.concepts.map((concept) => (
                                <Link
                                  key={concept.key}
                                  to={`/learn/${concept.key}`}
                                  className={`progress-kc ${concept.locked ? "is-locked" : ""} ${concept.is_next ? "is-next" : ""}`}
                                >
                                  <div>
                                    <strong>{concept.name}</strong>
                                    <small>
                                      {concept.target_depth_label} ·{" "}
                                      {concept.evidence_count > 0
                                        ? `${concept.evidence_count} answers`
                                        : "no evidence yet"}
                                      {concept.locked && (
                                        <>
                                          {" "}
                                          · <LockKeyhole size={10} /> locked
                                        </>
                                      )}
                                      {concept.eligible && !concept.locked
                                        ? " · eligible"
                                        : ""}
                                    </small>
                                  </div>
                                  <Badge tone={masteryStatusTone(concept.mastery_status)}>
                                    {masteryStatusLabel(concept.mastery_status)}
                                  </Badge>
                                </Link>
                              ))}
                            </div>
                          </div>
                        ))}
                      </div>
                    ))}
                  </div>
                </details>
              ))}
            </div>
          </section>
        </>
      )}
    </AppShell>
  );
}
