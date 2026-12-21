import { useEffect, useMemo, useState } from "react";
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
import type { Edge, Node, NodeProps } from "@xyflow/react";
import type {
  DiagnosisFinding,
  DiagnosisResponse,
  FindingState,
  GraphEdge,
  GraphKC,
  KnowledgeGraph as KnowledgeGraphData,
} from "../../types";
import {
  computeGraphLayout,
  edgeKey,
  findingStateDisplay,
  pathToEdgePairs,
  questionAvailability,
  questionAvailabilityDisplay,
} from "../../lib/diagnosis";
import type { QuestionAvailability } from "../../lib/diagnosis";

type NodeVisualState = FindingState | "unassessed" | "target";

type KcNodeData = {
  kc: GraphKC;
  state: NodeVisualState;
  isTarget: boolean;
  isFoundation: boolean;
  isMainArea: boolean;
  questionAvailability: QuestionAvailability;
  answerCount: number;
  softPath: boolean;
};

type KcFlowNode = Node<KcNodeData, "kc">;

const STATE_COLORS: Record<NodeVisualState, string> = {
  confirmed: "#8a632f",
  suspected: "#b38748",
  rejected: "#55715f",
  inconclusive: "#76716c",
  unassessed: "#b3a8a0",
  target: "#362417",
};

const HARD_EDGE_COLOR = "#6b5d55";
const SOFT_EDGE_COLOR = "#9a8b82";

function KcNode({ data, selected }: NodeProps<KcFlowNode>) {
  const stateText = data.isTarget
    ? "Selected topic"
    : findingStateDisplay(
        data.state === "target" ? "unassessed" : data.state,
        data.answerCount,
      ).short;
  const availability = questionAvailabilityDisplay(data.questionAvailability);

  return (
    <div
      className={`kg-node state-${data.state}${selected || data.isTarget ? " selected" : ""}${
        data.isTarget ? " target" : ""
      }${data.isMainArea ? " primary-root" : ""}`}
      data-kc={data.kc.id}
    >
      <Handle type="target" position={Position.Left} />
      <div className="kg-node-top">
        <span className="kg-node-dot" />
        {data.isFoundation && <span className="kg-tag foundation-tag">START HERE</span>}
        {data.isMainArea && (
          <span className="kg-tag root-tag">SUGGESTED FOCUS</span>
        )}
      </div>
      <strong className="kg-node-name">{data.kc.name}</strong>
      <div className="kg-node-state">
        <span>{stateText}</span>
        {data.softPath && <span className="kg-tag">HELPFUL BACKGROUND</span>}
        {availability && (
          <span className="kg-tag limit-tag">{availability.short}</span>
        )}
      </div>
      <Handle type="source" position={Position.Right} />
    </div>
  );
}

const nodeTypes = { kc: KcNode };

type HighlightedEdge = { state: FindingState };

function buildHighlightedEdges(
  diagnosis: DiagnosisResponse | null,
  targetKc: string | null,
): Map<string, HighlightedEdge> {
  const highlighted = new Map<string, HighlightedEdge>();
  if (!diagnosis || !targetKc || diagnosis.target_kc !== targetKc) return highlighted;

  const selectedFinding = diagnosis.findings.find((finding) => finding.kc_id === targetKc);
  if (selectedFinding) {
    for (const [from, to] of pathToEdgePairs(selectedFinding.path)) {
      highlighted.set(edgeKey(from, to), { state: selectedFinding.state });
    }
    return highlighted;
  }

  if (diagnosis.primary_root_kc) {
    const rootFinding = diagnosis.findings.find(
      (finding) => finding.kc_id === diagnosis.primary_root_kc,
    );
    if (rootFinding) {
      for (const [from, to] of pathToEdgePairs(rootFinding.path)) {
        highlighted.set(edgeKey(from, to), { state: rootFinding.state });
      }
    }
  }
  return highlighted;
}

function buildKcNodeData({
  kc,
  finding,
  isTarget,
  isFoundation,
  isMainArea,
}: {
  kc: GraphKC;
  finding: DiagnosisFinding | undefined;
  isTarget: boolean;
  isFoundation: boolean;
  isMainArea: boolean;
}): KcNodeData {
  const state: NodeVisualState = isTarget
    ? "target"
    : finding
      ? finding.state
      : "unassessed";

  return {
    kc,
    state,
    isTarget,
    isFoundation,
    isMainArea,
    questionAvailability: questionAvailability(finding),
    answerCount: finding?.total_answers ?? 0,
    softPath: finding?.is_soft_path ?? false,
  };
}

function buildInitialNodes(
  graph: KnowledgeGraphData,
  layout: ReturnType<typeof computeGraphLayout>,
  diagnosis: DiagnosisResponse | null,
  targetKc: string | null,
  foundationIds: Set<string>,
): KcFlowNode[] {
  const findingsByKc = new Map(
    (diagnosis?.findings ?? []).map((finding) => [finding.kc_id, finding]),
  );

  return graph.kcs.map((kc) => {
    const position = layout[kc.id] ?? { x: 0, y: 0, column: 0 };
    return {
      id: kc.id,
      type: "kc",
      position: { x: position.x, y: position.y },
      draggable: false,
      connectable: false,
      selectable: true,
      selected: targetKc === kc.id,
      data: buildKcNodeData({
        kc,
        finding: findingsByKc.get(kc.id),
        isTarget: targetKc === kc.id,
        isFoundation: foundationIds.has(kc.id),
        isMainArea: diagnosis?.primary_root_kc === kc.id,
      }),
    };
  });
}

function KnowledgeGraphCanvas({
  graph,
  diagnosis,
  targetKc,
  onSelectKc,
}: {
  graph: KnowledgeGraphData;
  diagnosis: DiagnosisResponse | null;
  targetKc: string | null;
  onSelectKc: (kcId: string) => void;
}) {
  const activeDiagnosis =
    diagnosis && targetKc && diagnosis.target_kc === targetKc ? diagnosis : null;

  const layout = useMemo(
    () => computeGraphLayout(graph.kcs, graph.edges),
    [graph.kcs, graph.edges],
  );

  // Structural roots are derived from the canonical graph, never from learner evidence.
  const foundationIds = useMemo(() => {
    const withIncoming = new Set(graph.edges.map((edge) => edge.to));
    return new Set(
      graph.kcs.filter((kc) => !withIncoming.has(kc.id)).map((kc) => kc.id),
    );
  }, [graph.kcs, graph.edges]);

  const kcsById = useMemo(
    () => new Map(graph.kcs.map((kc) => [kc.id, kc])),
    [graph.kcs],
  );

  const [initialNodes] = useState(() =>
    buildInitialNodes(graph, layout, activeDiagnosis, targetKc, foundationIds),
  );
  const [nodes, setNodes, onNodesChange] = useNodesState<KcFlowNode>(initialNodes);

  // Keep diagnosis-driven node data in sync without touching controlled positions.
  useEffect(() => {
    const findingsByKc = new Map(
      (activeDiagnosis?.findings ?? []).map((finding) => [finding.kc_id, finding]),
    );

    setNodes((currentNodes) =>
      currentNodes.map((node) => {
        const kc = kcsById.get(node.id);
        if (!kc) return node;
        return {
          ...node,
          draggable: false,
          connectable: false,
          selected: targetKc === node.id,
          data: buildKcNodeData({
            kc,
            finding: findingsByKc.get(node.id),
            isTarget: targetKc === node.id,
            isFoundation: foundationIds.has(node.id),
            isMainArea: activeDiagnosis?.primary_root_kc === node.id,
          }),
        };
      }),
    );
  }, [activeDiagnosis, targetKc, foundationIds, kcsById, setNodes]);

  const { fitView } = useReactFlow();

  const edges = useMemo<Edge[]>(() => {
    const highlighted = buildHighlightedEdges(activeDiagnosis, targetKc);

    return graph.edges.map((edge: GraphEdge) => {
      const key = edgeKey(edge.from, edge.to);
      const highlight = highlighted.get(key);
      const isSoft = edge.type === "soft";
      const stroke = highlight
        ? STATE_COLORS[highlight.state]
        : isSoft
          ? SOFT_EDGE_COLOR
          : HARD_EDGE_COLOR;

      return {
        id: key,
        source: edge.from,
        target: edge.to,
        type: "smoothstep",
        markerEnd: {
          type: MarkerType.ArrowClosed,
          width: 18,
          height: 18,
          color: stroke,
        },
        style: {
          stroke,
          strokeWidth: highlight ? 2.6 : 1.6,
          strokeDasharray: isSoft ? "6 5" : undefined,
        },
      };
    });
  }, [graph.edges, activeDiagnosis, targetKc]);

  return (
    <div className="kg-wrap">
      <div className="kg-toolbar">
        <div className="kg-legend" aria-label="Graph legend">
          <span>
            <i className="kg-line hard" /> Required concept
          </span>
          <span>
            <i className="kg-line soft" /> Helpful background
          </span>
          <span>
            <i className="kg-dot confirmed" /> Needs practice
          </span>
          <span>
            <i className="kg-dot suspected" /> Possible difficulty
          </span>
          <span>
            <i className="kg-dot rejected" /> No gap detected
          </span>
          <span>
            <i className="kg-dot inconclusive" /> Not enough evidence
          </span>
          <span>
            <i className="kg-dot unassessed" /> Not checked for this diagnosis
          </span>
          <span>
            <i className="kg-dot target" /> Selected topic
          </span>
          <span>
            <i className="kg-tag foundation-tag">START HERE</i> No prerequisite edges
          </span>
          <span>
            <i className="kg-tag root-tag">SUGGESTED FOCUS</i> Main topic to review
          </span>
          <span className="kg-legend-note">
            Question-bank availability is separate from learner evidence.
          </span>
        </div>
        <button
          type="button"
          className="secondary-btn kg-reset-btn"
          onClick={() => void fitView({ padding: 0.18 })}
        >
          Fit graph
        </button>
      </div>

      <div className="kg-canvas">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          onNodesChange={onNodesChange}
          onNodeClick={(_event, node) => onSelectKc(node.id)}
          fitView
          fitViewOptions={{ padding: 0.18 }}
          minZoom={0.4}
          maxZoom={1.8}
          nodesDraggable={false}
          nodesConnectable={false}
          elementsSelectable
          selectNodesOnDrag={false}
          proOptions={{ hideAttribution: true }}
        >
          <Background gap={22} size={1} color="#d8c9bb" />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
      <p className="kg-hint">
        Drag a node to reposition it. Drag empty canvas to pan. Use the controls or
        scroll to zoom. Click a concept node to diagnose it as the target concept.
      </p>
    </div>
  );
}

export default function KnowledgeGraph({
  graph,
  diagnosis,
  targetKc,
  onSelectKc,
}: {
  graph: KnowledgeGraphData;
  diagnosis: DiagnosisResponse | null;
  targetKc: string | null;
  onSelectKc: (kcId: string) => void;
}) {
  return (
    <ReactFlowProvider>
      <KnowledgeGraphCanvas
        graph={graph}
        diagnosis={diagnosis}
        targetKc={targetKc}
        onSelectKc={onSelectKc}
      />
    </ReactFlowProvider>
  );
}
