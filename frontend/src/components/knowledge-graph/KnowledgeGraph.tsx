import { useMemo } from "react";
import {
  Background,
  Controls,
  Handle,
  MarkerType,
  MiniMap,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { LockKeyhole } from "lucide-react";
import {
  masteryStatusLabel,
  progressConcepts,
} from "../../lib/curriculum";
import type {
  ConceptProgress,
  CurriculumGraph,
  CurriculumProgress,
  GraphNode,
} from "../../types";

type ConceptNodeData = {
  name: string;
  moduleName: string;
  status: string;
  statusLabel: string;
  masteryLabel: string;
  targetLabel: string;
  locked: boolean;
  eligible: boolean;
  isNext: boolean;
};

const NODE_X_GAP = 228;
const NODE_Y_GAP = 162;

function ConceptNode({ data }: NodeProps) {
  const node = data as ConceptNodeData;
  const status = node.status || "not_started";

  return (
    <div
      className={`graph-node ${status} ${node.locked ? "locked" : ""} ${node.isNext ? "next" : ""}`}
    >
      <Handle type="target" position={Position.Top} />
      <div className="graph-node-top">
        <span className="graph-dot" />
        <span>{node.statusLabel}</span>
        {node.locked && <LockKeyhole size={10} />}
        {node.isNext && <span className="graph-next-tag">UP NEXT</span>}
      </div>
      <strong>{node.name}</strong>
      <div className="graph-node-meta">
        <span>{node.moduleName}</span>
        <b>{node.targetLabel}</b>
      </div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

function buildLayeredNodes(
  graph: CurriculumGraph,
  progressByKey: Map<string, ConceptProgress>,
  scopeLabel: string,
): Node<ConceptNodeData>[] {
  const ordered = [...graph.nodes].sort((a, b) => a.order_index - b.order_index);
  const hardEdges = graph.edges.filter((edge) => edge.edge_type === "hard");
  const levels = new Map<string, number>();

  // Catalog order is a valid topological order, so one pass over the hard
  // edges is enough to compute the longest-path depth of every node.
  for (const node of ordered) {
    let level = 0;
    for (const edge of hardEdges) {
      if (edge.to_key === node.key) {
        level = Math.max(level, (levels.get(edge.from_key) ?? 0) + 1);
      }
    }
    levels.set(node.key, level);
  }

  const layers = new Map<number, GraphNode[]>();
  for (const node of ordered) {
    const level = levels.get(node.key) ?? 0;
    const bucket = layers.get(level);
    if (bucket) bucket.push(node);
    else layers.set(level, [node]);
  }

  const nodes: Node<ConceptNodeData>[] = [];
  const sortedLevels = [...layers.keys()].sort((a, b) => a - b);
  for (const level of sortedLevels) {
    const row = layers.get(level) ?? [];
    const width = (row.length - 1) * NODE_X_GAP;
    row.forEach((graphNode, index) => {
      const progress = progressByKey.get(graphNode.key);
      const status = progress?.mastery_status ?? "not_started";
      const targetLabel = progress
        ? progress.target_depth_label
        : graphNode.fundamentals_depth !== null &&
            graphNode.interview_ready_depth === null
          ? "Fundamentals"
          : scopeLabel;
      nodes.push({
        id: graphNode.key,
        type: "concept",
        position: {
          x: index * NODE_X_GAP - width / 2,
          y: level * NODE_Y_GAP,
        },
        data: {
          name: graphNode.name,
          moduleName: graphNode.module_name,
          status,
          statusLabel: masteryStatusLabel(status).toUpperCase(),
          masteryLabel: progress?.mastery_label ?? "no_evidence",
          targetLabel,
          locked: progress?.locked ?? false,
          eligible: progress?.eligible ?? false,
          isNext: progress?.is_next ?? false,
        },
      });
    });
  }
  return nodes;
}

function nodeFill(status: string): string {
  if (status === "weak") return "#362417";
  if (status === "mastered") return "#92817a";
  if (status === "learning") return "#c9a27c";
  return "#f1dabf";
}

export default function KnowledgeGraph({
  graph,
  progress,
  onSelect,
}: {
  graph: CurriculumGraph;
  progress: CurriculumProgress;
  onSelect?: (conceptKey: string) => void;
}) {
  const progressByKey = useMemo(
    () =>
      new Map(
        progressConcepts(progress.modules).map((concept) => [concept.key, concept]),
      ),
    [progress],
  );

  const nodes = useMemo(
    () =>
      buildLayeredNodes(
        graph,
        progressByKey,
        progress.scope === "fundamentals" ? "Fundamentals" : "Interview ready",
      ),
    [graph, progressByKey, progress.scope],
  );

  const flowEdges = useMemo<Edge[]>(
    () =>
      graph.edges.map((edge) => {
        const hard = edge.edge_type === "hard";
        return {
          id: `${edge.edge_type}:${edge.from_key}->${edge.to_key}`,
          source: edge.from_key,
          target: edge.to_key,
          type: "smoothstep",
          label: hard ? undefined : "soft",
          labelStyle: { fontSize: 8, fill: "#92817a", fontFamily: "DM Mono" },
          markerEnd: {
            type: MarkerType.ArrowClosed,
            width: 13,
            height: 13,
            color: hard ? "#766b65" : "#c4b5a6",
          },
          style: hard
            ? { stroke: "#766b65", strokeWidth: 1.5 }
            : { stroke: "#c4b5a6", strokeWidth: 1.1, strokeDasharray: "5 5" },
          data: { edgeType: edge.edge_type, rationale: edge.rationale },
        };
      }),
    [graph],
  );

  return (
    <div className="graph-wrap">
      <ReactFlow
        nodes={nodes}
        edges={flowEdges}
        nodeTypes={{ concept: ConceptNode }}
        onNodeClick={(_, node) => onSelect?.(node.id)}
        nodesDraggable={false}
        fitView
        minZoom={0.2}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={22} size={1} color="#d8c9bb" />
        <Controls />
        <MiniMap nodeColor={(node) => nodeFill(String(node.data?.status ?? ""))} />
      </ReactFlow>
    </div>
  );
}
