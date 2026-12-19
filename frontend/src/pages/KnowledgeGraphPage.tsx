import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import AppShell from "../components/layout/AppShell";
import ScopeToggle from "../components/curriculum/ScopeToggle";
import KnowledgeGraph from "../components/knowledge-graph/KnowledgeGraph";
import StatusPanel from "../components/ui/StatusPanel";
import { scopeLabel } from "../lib/curriculum";
import { errorMessage } from "../services/api";
import { curriculumApi } from "../services/curriculum";
import type { CurriculumScope } from "../types";

export default function KnowledgeGraphPage() {
  const navigate = useNavigate();
  const [scopeOverride, setScopeOverride] = useState<CurriculumScope | null>(null);

  const progressQuery = useQuery({
    queryKey: ["curriculum", "progress", scopeOverride],
    queryFn: () => curriculumApi.progress(scopeOverride),
  });

  const graphQuery = useQuery({
    queryKey: ["curriculum", "graph", scopeOverride],
    queryFn: () => curriculumApi.graph(scopeOverride),
  });

  const progress = progressQuery.data;
  const graph = graphQuery.data;
  const effectiveScope = progress?.scope ?? scopeOverride ?? null;
  const loading = progressQuery.isLoading || graphQuery.isLoading;
  const error = progressQuery.error ?? graphQuery.error;

  return (
    <AppShell title="Knowledge graph" eyebrow="LEARNER MODEL">
      <div className="graph-page-head">
        <div>
          <h2>DSA prerequisite graph</h2>
          <p>
            {graph && progress
              ? `${scopeLabel(progress.scope)} scope · ${graph.node_count} concepts · ${graph.edge_count} prerequisite edges · ${progress.summary.mastered_count} mastered · ${progress.summary.eligible_count} eligible. Click a concept to open its lesson.`
              : "Real prerequisite edges and your mastery labels come from the Akademos curriculum API."}
          </p>
        </div>
        <ScopeToggle
          value={effectiveScope}
          onChange={setScopeOverride}
          disabled={loading}
        />
      </div>

      <div className="graph-legend-row">
        <div className="graph-legend">
          <span>
            <i className="lg mastered" /> Mastered
          </span>
          <span>
            <i className="lg learning" /> Learning
          </span>
          <span>
            <i className="lg weak" /> Needs practice
          </span>
          <span>
            <i className="lg not-started" /> Not started
          </span>
          <span>
            <i className="lg locked" /> Locked
          </span>
        </div>
        <div className="graph-legend">
          <span>
            <i className="edge-line hard" /> Hard prerequisite
          </span>
          <span>
            <i className="edge-line soft" /> Soft recommendation
          </span>
        </div>
      </div>

      {loading && (
        <StatusPanel
          variant="loading"
          title="Loading the prerequisite graph…"
          message="Reading curriculum nodes, real prerequisite edges, and your mastery labels."
        />
      )}

      {!loading && error && (
        <StatusPanel
          variant="error"
          title="Could not load the knowledge graph"
          message={errorMessage(error)}
          action={
            <button
              type="button"
              className="primary-btn"
              onClick={() => {
                void progressQuery.refetch();
                void graphQuery.refetch();
              }}
            >
              Try again
            </button>
          }
        />
      )}

      {!loading && !error && graph && progress && (
        <>
          <KnowledgeGraph
            graph={graph}
            progress={progress}
            onSelect={(key) => navigate(`/learn/${key}`)}
          />
          <p className="graph-footnote">
            Nodes are laid out by hard-prerequisite depth. Solid edges are hard
            prerequisites that gate eligibility; dashed soft edges are
            recommendations and never lock a concept.
          </p>
        </>
      )}
    </AppShell>
  );
}
