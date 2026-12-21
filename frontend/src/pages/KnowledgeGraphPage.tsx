import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import AppShell from "../components/layout/AppShell";
import StatusPanel from "../components/ui/StatusPanel";
import KnowledgeGraph from "../components/knowledge-graph/KnowledgeGraph";
import DiagnosisSummary from "../components/knowledge-graph/DiagnosisSummary";
import NodeDetails from "../components/knowledge-graph/NodeDetails";
import DiagnosticProbes from "../components/knowledge-graph/DiagnosticProbes";
import { ApiError, errorMessage, isAbortError } from "../services/api";
import { fetchDiagnosis, fetchKnowledgeGraph } from "../lib/diagnosis";
import type {
  DiagnosisResponse,
  GraphKC,
  KnowledgeGraph as KnowledgeGraphData,
} from "../types";

export default function KnowledgeGraphPage() {
  const [graph, setGraph] = useState<KnowledgeGraphData | null>(null);
  const [graphLoading, setGraphLoading] = useState(true);
  const [graphError, setGraphError] = useState<string | null>(null);

  const [targetKc, setTargetKc] = useState<string | null>(null);
  const [diagnosis, setDiagnosis] = useState<DiagnosisResponse | null>(null);
  const [diagnosisLoading, setDiagnosisLoading] = useState(false);
  const [diagnosisRefreshing, setDiagnosisRefreshing] = useState(false);
  const [diagnosisError, setDiagnosisError] = useState<string | null>(null);

  const graphAbortRef = useRef<AbortController | null>(null);
  const diagnosisAbortRef = useRef<AbortController | null>(null);
  const diagnosisSeqRef = useRef(0);
  const targetKcRef = useRef<string | null>(null);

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
      if (graphAbortRef.current === controller) {
        setGraphLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    void loadGraph();
    return () => {
      graphAbortRef.current?.abort();
      diagnosisAbortRef.current?.abort();
    };
  }, [loadGraph]);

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

  const selectTarget = useCallback(
    (kcId: string) => {
      // Re-clicking the current concept keeps the existing diagnosis result.
      if (targetKcRef.current === kcId) return;
      targetKcRef.current = kcId;
      setTargetKc(kcId);
      void loadDiagnosis(kcId);
    },
    [loadDiagnosis],
  );

  const refreshDiagnosis = useCallback((): Promise<void> => {
    if (!targetKc) return Promise.resolve();
    return loadDiagnosis(targetKc, { refresh: true });
  }, [targetKc, loadDiagnosis]);

  const kcsById = useMemo(() => {
    const map = new Map<string, GraphKC>();
    for (const kc of graph?.kcs ?? []) map.set(kc.id, kc);
    return map;
  }, [graph]);

  const selectedKc = targetKc ? (kcsById.get(targetKc) ?? null) : null;

  return (
    <AppShell title="Knowledge graph" eyebrow="LEARNER MODEL">
      <div className="graph-page-head">
        <div>
          <h2>DSA concept map</h2>
          <p>
            Explore how DSA concepts build on one another. Select a concept to
            inspect its current evidence and prerequisite relationships.
          </p>
        </div>
      </div>

      {graphLoading && (
        <StatusPanel
          variant="loading"
          title="Loading the knowledge graph…"
          message="The graph comes from the Akademos API, not from hardcoded browser data."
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

      {graph && (
        <>
          <div className="kg-layout">
            <section className="kg-graph-panel" aria-label="Knowledge graph">
              <KnowledgeGraph
                graph={graph}
                diagnosis={diagnosis}
                targetKc={targetKc}
                onSelectKc={selectTarget}
              />
            </section>

            <aside className="kg-side">
              {!targetKc && (
                <StatusPanel
                  variant="info"
                  title="Select a concept"
                  message="Click any concept node in the graph to use it as the diagnosis target. The diagnosis uses your saved answers from the server."
                />
              )}

              {targetKc && diagnosisLoading && (
                <StatusPanel
                  variant="loading"
                  title={`Loading diagnosis for ${selectedKc?.name ?? "this topic"}…`}
                  message="The Akademos API computes the diagnosis from your saved answers."
                />
              )}

              {targetKc && !diagnosisLoading && diagnosisError && (
                <StatusPanel
                  variant="error"
                  title={`Could not load results for ${selectedKc?.name ?? "this topic"}`}
                  message={diagnosisError}
                  action={
                    <button
                      className="primary-btn"
                      onClick={() => void loadDiagnosis(targetKc)}
                    >
                      Try again
                    </button>
                  }
                />
              )}

              {diagnosisRefreshing && (
                <p className="kg-refreshing" role="status">
                  Refreshing diagnosis…
                </p>
              )}

              {diagnosis && !diagnosisLoading && (
                <DiagnosisSummary diagnosis={diagnosis} kcsById={kcsById} />
              )}

              <NodeDetails
                kc={selectedKc}
                graph={graph}
                diagnosis={diagnosis}
                targetKc={targetKc}
              />
            </aside>
          </div>

          {targetKc &&
            diagnosis &&
            diagnosis.recommended_probes.length > 0 &&
            !diagnosisLoading &&
            !diagnosisError && (
            <section className="kg-probes-section">
              <div className="kg-probes-head">
                <h2>Questions to help us understand why</h2>
                <p>
                  Akademos presents these questions in the order selected by the
                  diagnosis. Your answer determines what it checks next.
                </p>
              </div>
              <DiagnosticProbes
                targetKc={targetKc}
                probes={diagnosis.recommended_probes}
                kcsById={kcsById}
                onRefresh={refreshDiagnosis}
              />
            </section>
          )}
        </>
      )}
    </AppShell>
  );
}
