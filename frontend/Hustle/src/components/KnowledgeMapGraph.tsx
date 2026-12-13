import { useMemo } from 'react';
import ReactFlow, {
  Background,
  Controls,
  Handle,
  MarkerType,
  MiniMap,
  Position,
} from 'reactflow';
import type { Edge, Node, NodeProps } from 'reactflow';
import 'reactflow/dist/style.css';
import type { GraphEdge, GraphNode, MasteryStatus } from '../lib/types';
import { MasteryBadge } from './MasteryBadge';

interface ConceptNodeData {
  concept: GraphNode;
  selected: boolean;
  highlighted: boolean;
  dimmed: boolean;
  onFocusNode: (id: number | null) => void;
}

const BORDER_BY_STATUS: Record<MasteryStatus, string> = {
  green: 'border-mastered/60',
  yellow: 'border-learning/60',
  red: 'border-weak',
  untested: 'border-untested/50',
};

function ConceptNode({ data }: NodeProps<ConceptNodeData>) {
  const { concept, selected, highlighted, dimmed, onFocusNode } = data;
  const ringClass = selected
    ? 'ring-2 ring-accent-indigo border-accent-indigo'
    : highlighted
      ? 'ring-2 ring-accent-cyan border-accent-cyan'
      : BORDER_BY_STATUS[concept.status];

  return (
    <div
      tabIndex={0}
      role="button"
      aria-label={`${concept.name}, ${Math.round(concept.mastery * 100)} percent`}
      onMouseEnter={() => onFocusNode(concept.id)}
      onMouseLeave={() => onFocusNode(null)}
      onFocus={() => onFocusNode(concept.id)}
      onBlur={() => onFocusNode(null)}
      className={`w-[216px] rounded-lg bg-light-surface dark:bg-dark-surface border-2 ${ringClass} p-3 shadow-sm transition-all duration-state-change focus-visible:outline-none cursor-pointer ${
        dimmed ? 'opacity-35' : 'opacity-100'
      }`}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!w-2 !h-2 !bg-accent-indigo !border-0"
      />
      <div className="flex flex-col gap-2">
        <MasteryBadge status={concept.status} mastery={concept.mastery} compact />
        <div
          title={concept.name}
          className="text-[14px] leading-5 font-medium text-light-on-surface dark:text-dark-on-surface truncate"
        >
          {concept.name}
        </div>
      </div>
      <Handle
        type="source"
        position={Position.Right}
        className="!w-2 !h-2 !bg-accent-indigo !border-0"
      />
    </div>
  );
}

const NODE_TYPES = { concept: ConceptNode };

function computeDepthMap(nodes: GraphNode[], edges: GraphEdge[]): Map<number, number> {
  const parents = new Map<number, number[]>();
  for (const n of nodes) {
    parents.set(n.id, [...n.prerequisite_ids]);
  }
  for (const e of edges) {
    const list = parents.get(e.to);
    if (list && !list.includes(e.from)) {
      list.push(e.from);
    }
  }

  const memo = new Map<number, number>();
  const visiting = new Set<number>();

  function getDepth(id: number): number {
    if (memo.has(id)) return memo.get(id)!;
    if (visiting.has(id)) return 0;
    visiting.add(id);
    const prereqs = parents.get(id) ?? [];
    let d = 0;
    for (const p of prereqs) {
      d = Math.max(d, getDepth(p) + 1);
    }
    visiting.delete(id);
    memo.set(id, d);
    return d;
  }

  for (const n of nodes) {
    getDepth(n.id);
  }
  return memo;
}

function getAncestorSet(targetId: number, edges: GraphEdge[]): Set<number> {
  const result = new Set<number>([targetId]);
  const queue: number[] = [targetId];
  while (queue.length > 0) {
    const current = queue.shift()!;
    for (const e of edges) {
      if (e.to === current && !result.has(e.from)) {
        result.add(e.from);
        queue.push(e.from);
      }
    }
  }
  return result;
}

export interface KnowledgeMapGraphProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedNodeId: number | null;
  activeHighlightId: number | null;
  onSelectNode: (id: number) => void;
  onHighlightNode: (id: number | null) => void;
}

export function KnowledgeMapGraph({
  nodes,
  edges,
  selectedNodeId,
  activeHighlightId,
  onSelectNode,
  onHighlightNode,
}: KnowledgeMapGraphProps) {
  const focusTarget = activeHighlightId ?? selectedNodeId;

  const chainSet = useMemo(() => {
    if (focusTarget == null) return null;
    return getAncestorSet(focusTarget, edges);
  }, [focusTarget, edges]);

  const rfNodes = useMemo<Node<ConceptNodeData>[]>(() => {
    const depthMap = computeDepthMap(nodes, edges);
    const columns = new Map<number, GraphNode[]>();
    for (const node of nodes) {
      const d = depthMap.get(node.id) ?? 0;
      const list = columns.get(d) ?? [];
      list.push(node);
      columns.set(d, list);
    }

    const sortedDepths = [...columns.keys()].sort((a, b) => a - b);
    const maxColLen = Math.max(1, ...[...columns.values()].map((c) => c.length));

    const layouted: Node<ConceptNodeData>[] = [];
    for (const d of sortedDepths) {
      const colNodes = columns.get(d) ?? [];
      const yOffset = ((maxColLen - colNodes.length) * 124) / 2;
      colNodes.forEach((concept, rowIdx) => {
        const isChain = chainSet ? chainSet.has(concept.id) : false;
        layouted.push({
          id: String(concept.id),
          type: 'concept',
          position: { x: d * 280, y: yOffset + rowIdx * 124 },
          sourcePosition: Position.Right,
          targetPosition: Position.Left,
          data: {
            concept,
            selected: selectedNodeId === concept.id,
            highlighted: Boolean(chainSet && isChain && concept.id !== selectedNodeId),
            dimmed: Boolean(chainSet && !isChain),
            onFocusNode: onHighlightNode,
          },
        });
      });
    }
    return layouted;
  }, [nodes, edges, selectedNodeId, chainSet, onHighlightNode]);

  const rfEdges = useMemo<Edge[]>(() => {
    const nodeById = new Map(nodes.map((n) => [n.id, n]));
    return edges.map((e) => {
      const inChain = chainSet ? chainSet.has(e.from) && chainSet.has(e.to) : false;
      const sourceNode = nodeById.get(e.from);
      const isWeakEdge = sourceNode?.status === 'red' || nodeById.get(e.to)?.status === 'red';
      const stroke = inChain
        ? isWeakEdge
          ? '#FF5C5C'
          : '#7C5CFF'
        : isWeakEdge
          ? '#FF5C5C'
          : '#6B7280';

      return {
        id: `e-${e.from}-${e.to}`,
        source: String(e.from),
        target: String(e.to),
        type: 'smoothstep',
        animated: inChain,
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: stroke,
        },
        style: {
          stroke,
          strokeWidth: inChain ? 2.5 : 1.5,
          opacity: chainSet ? (inChain ? 1 : 0.2) : 0.75,
        },
      };
    });
  }, [nodes, edges, chainSet]);

  return (
    <div className="w-full h-[520px] sm:h-[640px] lg:h-[calc(100vh-96px)] bg-light-background dark:bg-dark-background">
      <ReactFlow
        nodes={rfNodes}
        edges={rfEdges}
        nodeTypes={NODE_TYPES}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        minZoom={0.4}
        maxZoom={1.6}
        onNodeClick={(_, node) => onSelectNode(Number(node.id))}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={20} size={1} color="#94A3B8" className="opacity-25" />
        <Controls showInteractive={false} />
        <MiniMap
          pannable
          zoomable
          nodeColor={(node) => {
            const data = node.data as ConceptNodeData | undefined;
            const status = data?.concept?.status;
            if (status === 'green') return '#2ECC71';
            if (status === 'yellow') return '#F5B942';
            if (status === 'red') return '#FF5C5C';
            return '#6B7280';
          }}
        />
      </ReactFlow>
    </div>
  );
}
