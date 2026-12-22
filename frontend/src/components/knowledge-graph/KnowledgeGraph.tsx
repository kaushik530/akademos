import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Background,
  Controls,
  Handle,
  MarkerType,
  Position,
  ReactFlow,
  ReactFlowProvider,
  useNodesState,
  useReactFlow,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { Edge, Node, NodeProps, Viewport } from "@xyflow/react";
import type {
  DiagnosisResponse,
  FindingState,
  GraphEdge,
  GraphKC,
  GraphStage,
  KnowledgeGraph as KnowledgeGraphData,
} from "../../types";
import { edgeKey, findingStateDisplay, pathToEdgePairs } from "../../lib/diagnosis";

type KcNodeData = {
  kc: GraphKC;
  finding: FindingState | null;
  investigating: boolean;
  isTarget: boolean;
  onSelect: (kcId: string) => void;
};

type StageBandData = { stage: GraphStage };
type KcFlowNode = Node<KcNodeData, "kc">;
type StageBandFlowNode = Node<StageBandData, "stageBand">;
type GraphFlowNode = KcFlowNode | StageBandFlowNode;

const STAGE_X = -520;
const STAGE_WIDTH = 1360;
const STAGE_HEIGHT = 180;
const STAGE_STEP = 205;
const NODE_Y_OFFSET = 42;
const NODE_X: Record<string, number> = {
  ARR: -300,
  STKQ: -60,
  REC: 180,
  GRAPH: -300,
  TREE: 180,
  MEMO: 420,
  BIGO: 650,
  HEAP: -60,
  DP: 420,
  DIJK: -300,
};

const STATE_COLORS: Record<FindingState, string> = {
  confirmed: "#9b7656",
  suspected: "#b28a56",
  rejected: "#6f8269",
  inconclusive: "#999087",
};
const REQUIRED_EDGE = "#4f5148";
const HELPFUL_EDGE = "#969981";
const SELECTED_EDGE = "#748064";

function StageBand({ data }: NodeProps<StageBandFlowNode>) {
  const { stage } = data;
  return (
    <div className="kg-stage-band" aria-hidden="true">
      <div className="kg-stage-band-copy">
        <span className="kg-stage-number">STAGE {stage.id}</span>
        <strong>{stage.title}</strong>
        <p>{stage.description}</p>
      </div>
      <div className="kg-stage-band-rule" />
    </div>
  );
}

function KcNode({ data, selected }: NodeProps<KcFlowNode>) {
  const finding = data.finding;
  const display = finding ? findingStateDisplay(finding, 0) : null;
  const stateLabel = data.isTarget
    ? "Selected investigation target"
    : display?.text ?? "Learner evidence not shown";
  const className = [
    "kg-node",
    selected ? "selected" : "",
    data.kc.cross_cutting ? "cross-cutting" : "",
    data.isTarget ? "diagnosis-target" : "",
    finding ? `evidence-${finding}` : "",
  ].filter(Boolean).join(" ");

  return (
    <div className={className}>
      <Handle type="target" position={Position.Top} isConnectable={false} />
      <button
        type="button"
        className="kg-node-button"
        aria-label={`${data.kc.name}. ${stateLabel}. Select concept details.`}
        aria-pressed={Boolean(selected)}
        onClick={() => data.onSelect(data.kc.id)}
      >
        <span className="kg-node-overline">
          <span className="kg-node-id">{data.kc.id}</span>
          {data.kc.cross_cutting && <span className="kg-cross-tag">Cross-cutting</span>}
          {data.investigating && finding && (
            <span className={`kg-node-evidence kg-node-evidence--${finding}`}>
              {display?.short}
            </span>
          )}
        </span>
        <strong className="kg-node-title">{data.kc.name}</strong>
        <span className="kg-node-area">{data.kc.area}</span>
        {data.kc.cross_cutting && (
          <span className="kg-node-note">Applied across later stages</span>
        )}
      </button>
      <Handle type="source" position={Position.Bottom} isConnectable={false} />
    </div>
  );
}

const nodeTypes = { kc: KcNode, stageBand: StageBand };

function buildHighlightedEdges(
  diagnosis: DiagnosisResponse | null,
  targetKc: string | null,
): Map<string, FindingState> {
  const highlighted = new Map<string, FindingState>();
  if (!diagnosis || !targetKc || diagnosis.target_kc !== targetKc) return highlighted;

  const selectedFinding = diagnosis.findings.find((finding) => finding.kc_id === targetKc);
  if (selectedFinding) {
    for (const [from, to] of pathToEdgePairs(selectedFinding.path)) {
      highlighted.set(edgeKey(from, to), selectedFinding.state);
    }
    return highlighted;
  }

  if (diagnosis.primary_root_kc) {
    const rootFinding = diagnosis.findings.find(
      (finding) => finding.kc_id === diagnosis.primary_root_kc,
    );
    if (rootFinding) {
      for (const [from, to] of pathToEdgePairs(rootFinding.path)) {
        highlighted.set(edgeKey(from, to), rootFinding.state);
      }
    }
  }
  return highlighted;
}

function buildInitialNodes(
  graph: KnowledgeGraphData,
  diagnosis: DiagnosisResponse | null,
  investigating: boolean,
  selectedKcId: string | null,
  onSelect: (kcId: string) => void,
): GraphFlowNode[] {
  const findingsByKc = new Map(
    (investigating ? (diagnosis?.findings ?? []) : []).map((finding) => [
      finding.kc_id,
      finding.state,
    ]),
  );

  const stageNodes: StageBandFlowNode[] = graph.stages.map((stage) => ({
    id: `stage-${stage.id}`,
    type: "stageBand",
    position: { x: STAGE_X, y: (stage.id - 1) * STAGE_STEP },
    style: { width: STAGE_WIDTH, height: STAGE_HEIGHT },
    zIndex: -10,
    draggable: false,
    selectable: false,
    connectable: false,
    focusable: false,
    data: { stage },
  }));

  const kcNodes: KcFlowNode[] = graph.kcs.map((kc) => {
    const stage = graph.stages.find((item) => item.kcs.includes(kc.id));
    const isTarget = investigating && selectedKcId === kc.id;
    return {
      id: kc.id,
      type: "kc",
      position: {
        x: NODE_X[kc.id] ?? 0,
        y: ((stage?.id ?? 1) - 1) * STAGE_STEP + NODE_Y_OFFSET,
      },
      draggable: false,
      connectable: false,
      selectable: true,
      focusable: false,
      selected: selectedKcId === kc.id,
      zIndex: 2,
      data: {
        kc,
        finding: findingsByKc.get(kc.id) ?? null,
        investigating,
        isTarget,
        onSelect,
      },
    };
  });

  return [...stageNodes, ...kcNodes];
}

function KnowledgeGraphCanvas({
  graph,
  diagnosis,
  investigating,
  selectedKcId,
  initialViewport,
  onSelectKc,
  onViewportChange,
}: {
  graph: KnowledgeGraphData;
  diagnosis: DiagnosisResponse | null;
  investigating: boolean;
  selectedKcId: string | null;
  initialViewport: Viewport | null;
  onSelectKc: (kcId: string) => void;
  onViewportChange: (viewport: Viewport, lastOpenedKcId?: string | null) => void;
}) {
  const targetKc = investigating ? selectedKcId : null;
  const activeDiagnosis =
    investigating && diagnosis && targetKc && diagnosis.target_kc === targetKc
      ? diagnosis
      : null;

  const { fitView, getViewport } = useReactFlow();

  const selectNode = useCallback((kcId: string) => {
    onViewportChange(getViewport(), kcId);
    onSelectKc(kcId);
  }, [getViewport, onSelectKc, onViewportChange]);

  const [initialNodes] = useState(() =>
    buildInitialNodes(graph, activeDiagnosis, investigating, selectedKcId, selectNode),
  );
  const [nodes, setNodes, onNodesChange] = useNodesState<GraphFlowNode>(initialNodes);

  useEffect(() => {
    const findingsByKc = new Map(
      (activeDiagnosis?.findings ?? []).map((finding) => [finding.kc_id, finding.state]),
    );
    setNodes((currentNodes) => currentNodes.map((node) => {
      if (node.type === "stageBand") return node;
      const kc = graph.kcs.find((item) => item.id === node.id);
      if (!kc) return node;
      const isSelected = selectedKcId === node.id;
      return {
        ...node,
        selected: isSelected,
        data: {
          kc,
          finding: findingsByKc.get(node.id) ?? null,
          investigating,
          isTarget: investigating && targetKc === node.id,
          onSelect: selectNode,
        },
      };
    }));
  }, [activeDiagnosis, graph.kcs, investigating, selectedKcId, selectNode, setNodes, targetKc]);

  const edges = useMemo<Edge[]>(() => {
    const diagnosisEdges = buildHighlightedEdges(activeDiagnosis, targetKc);

    return graph.edges.map((edge: GraphEdge) => {
      const key = edgeKey(edge.from, edge.to);
      const diagnosisState = diagnosisEdges.get(key);
      const connectedToSelection = Boolean(
        selectedKcId && (edge.from === selectedKcId || edge.to === selectedKcId),
      );
      const stroke = diagnosisState
        ? STATE_COLORS[diagnosisState]
        : connectedToSelection
          ? SELECTED_EDGE
          : edge.type === "hard"
            ? REQUIRED_EDGE
            : HELPFUL_EDGE;

      return {
        id: key,
        source: edge.from,
        target: edge.to,
        type: "smoothstep",
        markerEnd: {
          type: MarkerType.ArrowClosed,
          width: 16,
          height: 16,
          color: stroke,
        },
        style: {
          stroke,
          strokeWidth: diagnosisState ? 2.8 : connectedToSelection ? 2.6 : 1.7,
          strokeDasharray: edge.type === "soft" ? "6 6" : undefined,
        },
      };
    });
  }, [graph.edges, activeDiagnosis, targetKc, selectedKcId]);

  const handleFitView = () => {
    void fitView({ padding: 0.055, duration: 350 }).then(() => {
      onViewportChange(getViewport());
    });
  };

  return (
    <div className="kg-wrap">
      <div className="kg-toolbar">
        <div className="kg-map-summary">
          <span><strong>{graph.kcs.length}</strong> concepts</span>
          <span><strong>{graph.edges.filter((edge) => edge.type === "hard").length}</strong> required links</span>
          <span><strong>{graph.edges.filter((edge) => edge.type === "soft").length}</strong> helpful links</span>
        </div>
        <button type="button" className="kg-fit-button" onClick={handleFitView}>Fit map</button>
      </div>

      <div className="kg-canvas">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          onNodesChange={onNodesChange}
          onNodeClick={(_event, node) => {
            if (node.type === "kc") selectNode(node.id);
          }}
          onMoveEnd={(_event, viewport) => onViewportChange(viewport)}
          defaultViewport={initialViewport ?? undefined}
          fitView={!initialViewport}
          fitViewOptions={{ padding: 0.055 }}
          minZoom={0.4}
          maxZoom={1.7}
          nodesDraggable={false}
          nodesConnectable={false}
          elementsSelectable
          selectNodesOnDrag={false}
          panOnDrag
          proOptions={{ hideAttribution: true }}
        >
          <Background gap={18} size={1} color="#e9e1d8" />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
      <div className="kg-legend" aria-label="Relationship legend">
        <span><i className="kg-legend-line required" /> Required prerequisite</span>
        <span><i className="kg-legend-line helpful" /> Helpful route, not a gate</span>
        <span><i className="kg-legend-cross" /> Cross-cutting skill, no dependency edge</span>
      </div>
    </div>
  );
}

export default function KnowledgeGraph({
  graph,
  diagnosis,
  investigating,
  selectedKcId,
  initialViewport,
  onSelectKc,
  onViewportChange,
}: {
  graph: KnowledgeGraphData;
  diagnosis: DiagnosisResponse | null;
  investigating: boolean;
  selectedKcId: string | null;
  initialViewport: Viewport | null;
  onSelectKc: (kcId: string) => void;
  onViewportChange: (viewport: Viewport, lastOpenedKcId?: string | null) => void;
}) {
  return (
    <ReactFlowProvider>
      <KnowledgeGraphCanvas
        graph={graph}
        diagnosis={diagnosis}
        investigating={investigating}
        selectedKcId={selectedKcId}
        initialViewport={initialViewport}
        onSelectKc={onSelectKc}
        onViewportChange={onViewportChange}
      />
    </ReactFlowProvider>
  );
}
