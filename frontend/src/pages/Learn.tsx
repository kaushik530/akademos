import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import AppShell from "../components/layout/AppShell";
import StatusPanel from "../components/ui/StatusPanel";
import { fetchKnowledgeGraph } from "../lib/diagnosis";
import { errorMessage, isAbortError } from "../services/api";
import type { GraphKC, KnowledgeGraph as KnowledgeGraphData } from "../types";
import "./Learn.css";

function relationshipLabel(type: "hard" | "soft", direction: "prerequisite" | "dependent"): string {
  if (direction === "prerequisite") {
    return type === "hard" ? "Required background" : "Helpful background";
  }
  return type === "hard" ? "Depends on this" : "Helpful background";
}

export default function Learn() {
  const { conceptId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const cameFromGraph =
    (location.state as { fromKnowledgeGraph?: boolean } | null)?.fromKnowledgeGraph === true;
  const isLibrary = conceptId === undefined;

  const [graph, setGraph] = useState<KnowledgeGraphData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const loadGraph = useCallback(async () => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setLoading(true);
    setError(null);

    try {
      const data = await fetchKnowledgeGraph(controller.signal);
      if (controller.signal.aborted) return;
      setGraph(data);
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted) return;
      setGraph(null);
      setError(errorMessage(err));
    } finally {
      if (abortRef.current === controller) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    void loadGraph();
    return () => {
      abortRef.current?.abort();
    };
  }, [loadGraph]);

  const kcsById = useMemo(() => {
    const map = new Map<string, GraphKC>();
    for (const kc of graph?.kcs ?? []) map.set(kc.id, kc);
    return map;
  }, [graph]);

  const concept = !isLibrary ? (kcsById.get(conceptId) ?? null) : null;
  const conceptFound = !isLibrary && graph !== null && concept !== null;

  const prerequisites = useMemo(
    () =>
      concept && graph
        ? graph.edges
            .filter((edge) => edge.to === concept.id)
            .map((edge) => ({ edge, kc: kcsById.get(edge.from) }))
            .filter((item) => item.kc !== undefined)
        : [],
    [concept, graph, kcsById],
  );

  const dependents = useMemo(
    () =>
      concept && graph
        ? graph.edges
            .filter((edge) => edge.from === concept.id)
            .map((edge) => ({ edge, kc: kcsById.get(edge.to) }))
            .filter((item) => item.kc !== undefined)
        : [],
    [concept, graph, kcsById],
  );

  const pageTitle = isLibrary
    ? "Concept library"
    : conceptFound
      ? concept.name
      : "Learning session";

  const renderLibrary = () => (
    <>
      <p className="panel-copy learn-intro">
        Browse every concept in the DSA concept map. Select a concept to see
        what it covers and which topics connect to it.
      </p>

      {graph && graph.kcs.length === 0 ? (
        <StatusPanel
          variant="empty"
          title="No concepts available yet"
          message="The concept library is empty right now. Please check back later."
        />
      ) : (
        <ul className="learn-library">
          {graph?.kcs.map((kc) => (
            <li key={kc.id} className="panel learn-card">
              <span className="eyebrow">{kc.area}</span>
              <h3>{kc.name}</h3>
              <p className="panel-copy">{kc.objective}</p>
              <p className="learn-meta">Difficulty {kc.difficulty}</p>
              <Link to={`/learn/${encodeURIComponent(kc.id)}`} className="learn-card-link">
                View concept <ArrowRight size={15} />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  );

  const renderConcept = () => {
    if (!concept) {
      return (
        <StatusPanel
          variant="empty"
          title="Concept not found"
          message="This concept is not in the current concept map. It may have been renamed or removed."
          action={
            <Link to="/learn" className="primary-btn">
              Back to concept library
            </Link>
          }
        />
      );
    }

    return (
      <>
        <nav className="learn-actions" aria-label="Concept navigation">
          {cameFromGraph ? (
            <button
              type="button"
              className="primary-btn"
              onClick={() => navigate(-1)}
            >
              Back to concept map
            </button>
          ) : (
            <Link to="/knowledge-graph" className="primary-btn">
              Back to concept map
            </Link>
          )}
          <Link to="/learn" className="learn-secondary-link">
            Concept library
          </Link>
        </nav>

        {/* Lesson material will be plugged in here once validated content
            exists for this concept. */}
        <StatusPanel
          variant="info"
          title="Lesson material is not connected yet"
          message={`Lesson material for “${concept.name}” is being prepared and is not available yet. No lesson has been published for this concept.`}
        />

        <section className="panel learn-overview">
          <div className="panel-head">
            <div>
              <span className="eyebrow">{concept.area}</span>
              <h3>About this concept</h3>
            </div>
          </div>
          <p className="panel-copy">{concept.objective}</p>
          <p className="learn-meta">Difficulty {concept.difficulty}</p>
        </section>

        <div className="learn-relationships">
          <section className="panel learn-relations">
            <span className="eyebrow">PREREQUISITES</span>
            <h3>What you should know first</h3>
            {prerequisites.length === 0 ? (
              <p className="panel-copy">
                You can start here. No earlier topics are required in the
                current concept map.
              </p>
            ) : (
              <ul className="learn-relation-list">
                {prerequisites.map(({ edge, kc }) => (
                  <li key={`${edge.from}-${edge.to}`}>
                    <Link to={`/learn/${encodeURIComponent(edge.from)}`}>
                      {kc!.name}
                    </Link>{" "}
                    <span className="learn-tag">
                      {relationshipLabel(edge.type, "prerequisite")}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="panel learn-relations">
            <span className="eyebrow">DEPENDENTS</span>
            <h3>Topics that build on this</h3>
            {dependents.length === 0 ? (
              <p className="panel-copy">
                No topics build on this one in the current concept map.
              </p>
            ) : (
              <ul className="learn-relation-list">
                {dependents.map(({ edge, kc }) => (
                  <li key={`${edge.from}-${edge.to}`}>
                    <Link to={`/learn/${encodeURIComponent(edge.to)}`}>
                      {kc!.name}
                    </Link>{" "}
                    <span className="learn-tag">
                      {relationshipLabel(edge.type, "dependent")}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </>
    );
  };

  return (
    <AppShell title={pageTitle} eyebrow={isLibrary ? "LEARN" : "CONCEPT"}>
      {loading && (
        <StatusPanel
          variant="loading"
          title="Loading concepts…"
          message="Concepts come from the Akademos knowledge graph, not from hardcoded browser data."
        />
      )}

      {!loading && error && (
        <StatusPanel
          variant="error"
          title="Could not load concepts"
          message={error}
          action={
            <button className="primary-btn" onClick={() => void loadGraph()}>
              Try again
            </button>
          }
        />
      )}

      {!loading && !error && graph && (isLibrary ? renderLibrary() : renderConcept())}
    </AppShell>
  );
}
