import { ArrowRight, ClipboardCheck, Sparkles, Target } from "lucide-react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import AppShell from "../components/layout/AppShell";
import Badge from "../components/ui/Badge";
import MasteryLabel from "../components/ui/MasteryLabel";
import StatusPanel from "../components/ui/StatusPanel";
import { useAuth } from "../context/AuthContext";
import { scopeLabel } from "../lib/curriculum";
import { errorMessage } from "../services/api";
import { curriculumApi } from "../services/curriculum";

export default function Dashboard() {
  const { user } = useAuth();
  const firstName = user?.name.trim().split(/\s+/)[0] ?? "";

  const progressQuery = useQuery({
    queryKey: ["curriculum", "progress", "default"],
    queryFn: () => curriculumApi.progress(),
  });

  const progress = progressQuery.data;
  const summary = progress?.summary;
  const next = progress?.next_concept ?? null;

  return (
    <AppShell title="Overview" eyebrow="YOUR LEARNING PLAN">
      <div className="welcome-row">
        <div>
          <h2>{firstName ? `Welcome, ${firstName}.` : "Welcome."}</h2>
          <p>
            {progress
              ? `Following the ${scopeLabel(progress.scope)} scope · ${progress.modules.length} modules · ${summary?.total_concepts ?? 0} concepts.`
              : "Your adaptive DSA plan is loaded from the Akademos API."}
          </p>
        </div>
        <Link to="/assessment" className="secondary-btn">
          Start assessment <ArrowRight size={15} />
        </Link>
      </div>

      {progressQuery.isLoading && (
        <StatusPanel
          variant="loading"
          title="Loading your curriculum progress…"
          message="Reading your assessment evidence and prerequisite eligibility from the Akademos API."
        />
      )}

      {progressQuery.isError && (
        <StatusPanel
          variant="error"
          title="Could not load your overview"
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

      {progress && summary && (
        <>
          <div className="metric-grid">
            <div className="metric">
              <span>Concepts in scope</span>
              <strong>{summary.total_concepts}</strong>
              <small>{summary.eligible_count} eligible to study now</small>
            </div>
            <div className="metric">
              <span>Mastered</span>
              <strong>{summary.mastered_count}</strong>
              <small>Looks solid in your assessment evidence</small>
            </div>
            <div className="metric">
              <span>Needs practice</span>
              <strong>{summary.weak_count}</strong>
              <small>{summary.learning_count} still in progress</small>
            </div>
            <div className="metric">
              <span>Locked</span>
              <strong>{summary.locked_count}</strong>
              <small>Waiting on hard prerequisites</small>
            </div>
          </div>

          <div className="dashboard-grid">
            <section className="panel">
              <div className="panel-head">
                <div>
                  <span className="eyebrow">NEXT ELIGIBLE CONCEPT</span>
                  <h3>What to study next</h3>
                </div>
                <Sparkles size={18} />
              </div>

              {next ? (
                <div className="next-card">
                  <span className="next-tag">{next.reason_label.toUpperCase()}</span>
                  <div className="next-title">
                    <div>
                      <h2>{next.name}</h2>
                      <p>
                        {next.module_name} · {next.target_depth_label} ·{" "}
                        {next.estimated_minutes} min
                      </p>
                    </div>
                    <MasteryLabel label={next.mastery_label} />
                  </div>
                  <p className="panel-copy">{next.description}</p>
                  <div className="next-foot">
                    <span>
                      <Target size={13} /> Unlocks {next.unlocks_count} dependent
                      {next.unlocks_count === 1 ? " concept" : " concepts"}
                    </span>
                    <Link to={`/learn/${next.key}`} className="primary-btn">
                      Start learning <ArrowRight size={15} />
                    </Link>
                  </div>
                </div>
              ) : (
                <StatusPanel
                  variant="info"
                  title="No eligible concept right now"
                  message="Every concept in this scope is either mastered or waiting on an unmet prerequisite. Review your knowledge graph or switch scope on the progress page."
                />
              )}
            </section>

            <section className="panel">
              <div className="panel-head">
                <div>
                  <span className="eyebrow">CURRICULUM SCOPE</span>
                  <h3>{scopeLabel(progress.scope)}</h3>
                </div>
                <Badge tone="dark">{progress.scope === "fundamentals" ? "L1–L3" : "L3–L5"}</Badge>
              </div>
              <p className="panel-copy">
                {summary.started_count} of {summary.total_concepts} concepts have
                assessment evidence. Mastery labels come from your existing BKT
                evidence; reading this page never changes them.
              </p>

              {progress.weak_concepts.length > 0 && (
                <div className="weak-list">
                  <span className="micro">NEEDS PRACTICE</span>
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
                      <Badge tone="warn">Practice</Badge>
                    </Link>
                  ))}
                </div>
              )}

              <div className="next-foot">
                <span>
                  {summary.eligible_count} concepts eligible · {summary.locked_count}{" "}
                  locked
                </span>
                <Link to="/progress" className="panel-link">
                  View progress <ArrowRight size={13} />
                </Link>
              </div>
            </section>
          </div>
        </>
      )}

      <section className="panel dashboard-assessment">
        <div className="panel-head">
          <div>
            <span className="eyebrow">AVAILABLE NOW</span>
            <h3>Diagnostic assessment</h3>
          </div>
          <ClipboardCheck size={18} />
        </div>
        <p className="panel-copy">
          Answer real questions from the validated question bank. Every submission
          is graded by the server and updates the primary knowledge component's
          mastery label.
        </p>
        <Link to="/assessment" className="primary-btn">
          Continue assessment <ArrowRight size={15} />
        </Link>
      </section>
    </AppShell>
  );
}
