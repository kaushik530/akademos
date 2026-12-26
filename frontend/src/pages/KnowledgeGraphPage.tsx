import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { GitBranch, List } from "lucide-react";
import AppShell from "../components/layout/AppShell";
import StatusPanel from "../components/ui/StatusPanel";
import KnowledgeGraph from "../components/knowledge-graph/KnowledgeGraph";
import GraphInspector from "../components/knowledge-graph/GraphInspector";
import { ApiError, errorMessage, isAbortError } from "../services/api";
import { fetchDiagnosis, fetchKnowledgeGraph } from "../lib/diagnosis";
import { useAuth } from "../context/AuthContext";
import type {
  DiagnosisResponse,
  GraphKC,
  KnowledgeGraph as KnowledgeGraphData,
} from "../types";
import "./KnowledgeGraphPage.css";

// Diagnosis content is loaded only after a learner explicitly opens an investigation.
const DiagnosisSummary = lazy(
  () => import("../components/knowledge-graph/DiagnosisSummary"),
);
const DiagnosticProbes = lazy(
  () => import("../components/knowledge-graph/DiagnosticProbes"),
);

type SavedViewport = { x: number; y: number; zoom: number };
type SavedView = { viewport: SavedViewport; lastOpenedKcId: string | null };
type ViewMode = "graph" | "list";

const VIEW_STORAGE_PREFIX = "akademos:knowledge-graph:view:v4:";
const MIN_ZOOM = 0.4;
const MAX_ZOOM = 1.8;

function isValidViewport(value: unknown): value is SavedViewport {
  if (!value || typeof value !== "object") return false;
  const { x, y, zoom } = value as Record<string, unknown>;
  return (
    typeof x === "number" &&
    Number.isFinite(x) &&
    typeof y === "number" &&
    Number.isFinite(y) &&
    typeof zoom === "number" &&
    Number.isFinite(zoom) &&
    zoom >= MIN_ZOOM &&
    zoom <= MAX_ZOOM
  );
}

function readSavedView(storageKey: string | null): SavedView | null {
  if (!storageKey) return null;
  try {
    const raw = sessionStorage.getItem(storageKey);
    if (!raw) return null;
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object") return null;
    const record = parsed as Record<string, unknown>;
    if (!isValidViewport(record.viewport)) return null;
    return {
      viewport: {
        x: record.viewport.x,
        y: record.viewport.y,
        zoom: record.viewport.zoom,
      },
      lastOpenedKcId:
        typeof record.lastOpenedKcId === "string" ? record.lastOpenedKcId : null,
    };
  } catch {
    return null;
  }
}

function writeSavedView(storageKey: string | null, view: SavedView): void {
  if (!storageKey) return;
  try {
    sessionStorage.setItem(storageKey, JSON.stringify(view));
  } catch {
    // Persistence is a convenience only; the graph must work without storage.
  }
}

function ConceptList({
  graph,
  selectedKcId,
  onSelect,
}: {
  graph: KnowledgeGraphData;
  selectedKcId: string | null;
  onSelect: (kcId: string) => void;
}) {
  const kcsById = new Map(graph.kcs.map((kc) => [kc.id, kc]));
  return (
    <div className="kgw-list-view">
      {graph.stages.map((stage) => (
        <section className="kgw-list-stage" key={stage.id}>
          <header className="kgw-list-stage-head">
            <span className="kgw-stage-number">STAGE {stage.id}</span>
            <div>
              <h3>{stage.title}</h3>
              <p>{stage.description}</p>
            </div>
          </header>
          <div className="kgw-list-cards">
            {stage.kcs.map((kcId) => {
              const kc = kcsById.get(kcId);
              if (!kc) return null;
              const prerequisites = graph.edges.filter((edge) => edge.to === kc.id);
              return (
                <button
                  type="button"
                  key={kc.id}
                  className={`kgw-list-card${selectedKcId === kc.id ? " selected" : ""}`}
                  aria-pressed={selectedKcId === kc.id}
                  onClick={() => onSelect(kc.id)}
                >
                  <span className="kgw-list-card-top">
                    <span>{kc.id}</span>
                    {kc.cross_cutting && <em>Cross-cutting</em>}
                  </span>
                  <strong>{kc.name}</strong>
                  <p>{kc.objective}</p>
                  <span className="kgw-list-card-foot">
                    {prerequisites.length === 0
                      ? "No direct prerequisites"
                      : `${prerequisites.length} direct relationship${prerequisites.length === 1 ? "" : "s"}`}
                    <span>{kc.minutes} min · difficulty {kc.difficulty}</span>
                  </span>
                </button>
              );
            })}
          </div>
        </section>
      ))}
    </div>
  );
}

export default function KnowledgeGraphPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { user, status: authStatus } = useAuth();
  const userId = user?.id ?? null;
  const storageKey = userId !== null ? `${VIEW_STORAGE_PREFIX}${userId}` : null;

  const [graph, setGraph] = useState<KnowledgeGraphData | null>(null);
  const [graphLoading, setGraphLoading] = useState(true);
  const [graphError, setGraphError] = useState<string | null>(null);

  const [savedView, setSavedView] = useState<SavedView | null>(null);
  const [savedViewLoaded, setSavedViewLoaded] = useState(false);
  const savedViewRef = useRef<SavedView | null>(null);
  const storageKeyRef = useRef<string | null>(null);
  storageKeyRef.current = storageKey;

  const [selectedKcIdState, setSelectedKcIdState] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<ViewMode>(() =>
    typeof window !== "undefined" && window.matchMedia("(max-width: 760px)").matches
      ? "list"
      : "graph",
  );

  const [diagnosis, setDiagnosis] = useState<DiagnosisResponse | null>(null);
  const [diagnosisLoading, setDiagnosisLoading] = useState(false);
  const [diagnosisRefreshing, setDiagnosisRefreshing] = useState(false);
  const [diagnosisError, setDiagnosisError] = useState<string | null>(null);

  const graphAbortRef = useRef<AbortController | null>(null);
  const diagnosisAbortRef = useRef<AbortController | null>(null);
  const diagnosisSeqRef = useRef(0);

  useEffect(() => {
    if (!storageKey) {
      if (authStatus === "anonymous" || authStatus === "unavailable") {
        setSavedViewLoaded(true);
      }
      return;
    }
    const view = readSavedView(storageKey);
    savedViewRef.current = view;
    setSavedView(view);
    setSelectedKcIdState(view?.lastOpenedKcId ?? null);
    setSavedViewLoaded(true);
  }, [storageKey, authStatus]);

  const loadGraph = useCallback(async () => {
    graphAbortRef.current?.abort();
    const controller = new AbortController();
    graphAbortRef.current = controller;
    setGraphLoading(true);
    setGraphError(null);

    try {
      const data = await fetchKnowledgeGraph(controller.signal);
      if (controller.signal.aborted) return;
      setGraph(data);
    } catch (error) {
      if (isAbortError(error) || controller.signal.aborted) return;
      setGraph(null);
      setGraphError(errorMessage(error));
    } finally {
      if (graphAbortRef.current === controller) setGraphLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadGraph();
    return () => {
      graphAbortRef.current?.abort();
      diagnosisAbortRef.current?.abort();
    };
  }, [loadGraph]);

  const kcsById = useMemo(() => {
    const map = new Map<string, GraphKC>();
    for (const kc of graph?.kcs ?? []) map.set(kc.id, kc);
    return map;
  }, [graph]);

  const investigateParam = searchParams.get("investigate");
  const hasInvestigateParam = searchParams.has("investigate");
  const investigationTargetKc =
    graph && investigateParam && kcsById.has(investigateParam)
      ? investigateParam
      : null;
  const investigating = investigationTargetKc !== null;
  const invalidInvestigation = Boolean(
    graph && hasInvestigateParam && !investigationTargetKc,
  );

  const selectedKcId =
    investigationTargetKc ??
    (selectedKcIdState && kcsById.has(selectedKcIdState)
      ? selectedKcIdState
      : graph?.stages[0]?.kcs[0] ?? graph?.kcs[0]?.id ?? null);
  const selectedKc = selectedKcId ? (kcsById.get(selectedKcId) ?? null) : null;

  const loadDiagnosis = useCallback(
    async (kc: string, options: { refresh?: boolean } = {}): Promise<void> => {
      diagnosisAbortRef.current?.abort();
      const controller = new AbortController();
      diagnosisAbortRef.current = controller;
      const seq = diagnosisSeqRef.current + 1;
      diagnosisSeqRef.current = seq;

      if (options.refresh) {
        setDiagnosisRefreshing(true);
      } else {
        setDiagnosisLoading(true);
        setDiagnosis(null);
      }
      setDiagnosisError(null);

      try {
        const data = await fetchDiagnosis(kc, controller.signal);
        if (seq !== diagnosisSeqRef.current || controller.signal.aborted) return;
        setDiagnosis(data);
      } catch (error) {
        if (isAbortError(error) || controller.signal.aborted) return;
        if (seq !== diagnosisSeqRef.current) return;
        setDiagnosis(null);
        if (error instanceof ApiError && error.status === 403) {
          const topicName = graph?.kcs.find((item) => item.id === kc)?.name ?? "This topic";
          setDiagnosisError(
            topicName + " is not included in your current learning track. Change your learning track in Preferences to access it.",
          );
        } else {
          setDiagnosisError(errorMessage(error));
        }
      } finally {
        if (seq === diagnosisSeqRef.current) {
          setDiagnosisLoading(false);
          setDiagnosisRefreshing(false);
        }
      }
    },
    [graph],
  );

  useEffect(() => {
    if (!investigationTargetKc) {
      diagnosisAbortRef.current?.abort();
      diagnosisSeqRef.current += 1;
      setDiagnosis(null);
      setDiagnosisLoading(false);
      setDiagnosisRefreshing(false);
      setDiagnosisError(null);
      return;
    }
    setSelectedKcIdState(investigationTargetKc);
    void loadDiagnosis(investigationTargetKc);
    return () => diagnosisAbortRef.current?.abort();
  }, [investigationTargetKc, loadDiagnosis]);

  const refreshDiagnosis = useCallback((): Promise<void> => {
    if (!investigationTargetKc) return Promise.resolve();
    return loadDiagnosis(investigationTargetKc, { refresh: true });
  }, [investigationTargetKc, loadDiagnosis]);

  const persistViewport = useCallback(
    (viewport: SavedViewport, lastOpenedKcId?: string | null) => {
      const next: SavedView = {
        viewport,
        lastOpenedKcId:
          lastOpenedKcId !== undefined
            ? lastOpenedKcId
            : (savedViewRef.current?.lastOpenedKcId ?? null),
      };
      savedViewRef.current = next;
      setSavedView(next);
      writeSavedView(storageKeyRef.current, next);
    },
    [],
  );

  const selectConcept = useCallback((kcId: string) => {
    setSelectedKcIdState(kcId);
    const current = savedViewRef.current;
    persistViewport(
      current?.viewport ?? { x: 0, y: 0, zoom: 1 },
      kcId,
    );
  }, [persistViewport]);

  const openConcept = useCallback((kcId: string) => {
    setSelectedKcIdState(kcId);
    navigate(`/learn/${encodeURIComponent(kcId)}`, {
      state: { fromKnowledgeGraph: true },
    });
  }, [navigate]);

  const openInvestigation = useCallback((kcId: string) => {
    setSelectedKcIdState(kcId);
    setSearchParams((current) => {
      const next = new URLSearchParams(current);
      next.set("investigate", kcId);
      return next;
    });
  }, [setSearchParams]);

  const closeInvestigation = useCallback(() => {
    setSearchParams((current) => {
      const next = new URLSearchParams(current);
      next.delete("investigate");
      return next;
    }, { replace: true });
  }, [setSearchParams]);

  const initialViewport =
    savedViewLoaded && savedView ? savedView.viewport : null;

  const inspectorFallback = (
    <StatusPanel
      variant="loading"
      title="Loading investigation…"
      message="Preparing the evidence panel."
    />
  );

  return (
    <AppShell
      title="Knowledge graph"
      eyebrow="LEARNING WORKSPACE"
      variant="workspace"
      initialSidebarOpen={false}
    >
      <div className="kgw-root">
        <header className="kgw-page-head">
          <div>
            <span className="micro">DSA / CURRICULUM MAP</span>
            <h2>Knowledge Graph</h2>
            <p>Concepts, their real dependencies, and a recommended route through the curriculum.</p>
          </div>
          <div className="kgw-view-toggle" role="group" aria-label="Choose graph or list view">
            <button
              type="button"
              className={viewMode === "graph" ? "active" : ""}
              aria-pressed={viewMode === "graph"}
              onClick={() => setViewMode("graph")}
            >
              <GitBranch size={15} /> Graph
            </button>
            <button
              type="button"
              className={viewMode === "list" ? "active" : ""}
              aria-pressed={viewMode === "list"}
              onClick={() => setViewMode("list")}
            >
              <List size={15} /> List
            </button>
          </div>
        </header>

        <div className="kgw-relationship-legend" aria-label="Relationship legend">
          <span><i className="kgw-legend-line is-required" />Required prerequisite · follow this before the connected concept</span>
          <span><i className="kgw-legend-line is-helpful" />Helpful relationship · useful context, not a strict blocker</span>
        </div>

        {graphLoading && (
          <StatusPanel
            variant="loading"
            title="Loading the knowledge graph…"
            message="The map is loaded from the validated curriculum API."
          />
        )}

        {!graphLoading && graphError && (
          <StatusPanel
            variant="error"
            title="Could not load the knowledge graph"
            message={graphError}
            action={
              <button className="primary-btn" onClick={() => void loadGraph()}>
                Try again
              </button>
            }
          />
        )}

        {graph && savedViewLoaded && (
          <div className={`kgw-workspace${investigating ? " investigating" : ""}`}>
            <main className="kgw-main-panel">
              {viewMode === "graph" ? (
                <KnowledgeGraph
                  graph={graph}
                  diagnosis={diagnosis}
                  investigating={investigating}
                  selectedKcId={selectedKcId}
                  initialViewport={initialViewport}
                  onSelectKc={setSelectedKcIdState}
                  onViewportChange={persistViewport}
                />
              ) : (
                <ConceptList
                  graph={graph}
                  selectedKcId={selectedKcId}
                  onSelect={selectConcept}
                />
              )}
            </main>

            <section className="kgw-side-panel">
              <div className="kgw-inspector-topline">
                <span className="micro">{investigating ? "PREREQUISITE INVESTIGATION" : "SELECTED CONCEPT"}</span>
                {investigating && (
                  <button
                    type="button"
                    className="kgw-close-investigation"
                    onClick={closeInvestigation}
                  >
                    Close
                  </button>
                )}
              </div>

              {invalidInvestigation && (
                <StatusPanel
                  variant="info"
                  title="Topic not in the concept map"
                  message="That investigation link does not match a concept in the current graph, so no diagnosis was requested."
                />
              )}

              <GraphInspector
                kc={selectedKc}
                graph={graph}
                onOpenConcept={openConcept}
                onInvestigate={openInvestigation}
              />

              {investigating && diagnosisLoading && (
                <StatusPanel
                  variant="loading"
                  title={`Investigating ${selectedKc?.name ?? "this topic"}…`}
                  message="The diagnosis is being computed from your saved assessment answers."
                />
              )}

              {investigating && !diagnosisLoading && diagnosisError && (
                <StatusPanel
                  variant="error"
                  title="Could not load diagnosis"
                  message={diagnosisError}
                  action={
                    <button
                      className="primary-btn"
                      onClick={() => investigationTargetKc && void loadDiagnosis(investigationTargetKc)}
                    >
                      Try again
                    </button>
                  }
                />
              )}

              {diagnosisRefreshing && (
                <p className="kgw-refreshing" role="status">Refreshing diagnosis…</p>
              )}

              {investigating && (
                <Suspense fallback={inspectorFallback}>
                  {diagnosis && !diagnosisLoading && (
                    <DiagnosisSummary diagnosis={diagnosis} kcsById={kcsById} />
                  )}
                  {diagnosis && diagnosis.recommended_probes.length > 0 && !diagnosisLoading && !diagnosisError && (
                    <section className="kgw-probes">
                      <h3>Questions to understand the difficulty</h3>
                      <p>Answer these in sequence. Your response determines what Akademos checks next.</p>
                      <DiagnosticProbes
                        targetKc={investigationTargetKc}
                        probes={diagnosis.recommended_probes}
                        kcsById={kcsById}
                        onRefresh={refreshDiagnosis}
                      />
                    </section>
                  )}
                </Suspense>
              )}
            </section>
          </div>
        )}
      </div>
    </AppShell>
  );
}
