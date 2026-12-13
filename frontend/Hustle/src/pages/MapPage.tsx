import { Network, Play, X } from 'lucide-react';
import { useCallback, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { AppShell } from '../components/AppShell';
import { Button } from '../components/Button';
import { KnowledgeMapGraph } from '../components/KnowledgeMapGraph';
import { MasteryBadge } from '../components/MasteryBadge';
import { Skeleton } from '../components/Skeleton';
import { EmptyState, ErrorState } from '../components/States';
import { documentGraph, listDocuments } from '../lib/api';
import type { GraphNode } from '../lib/types';
import { useAsyncData } from '../lib/useAsyncData';

export function MapPage() {
  const { docId } = useParams<{ docId: string }>();
  const documentId = Number(docId) || 1;
  const navigate = useNavigate();

  const [userSelectedId, setUserSelectedId] = useState<number | null | undefined>(undefined);
  const [hoveredNodeId, setHoveredNodeId] = useState<number | null>(null);

  const fetcher = useCallback(async () => {
    const [graphRes, docsRes] = await Promise.all([
      documentGraph(documentId),
      listDocuments().catch(() => null),
    ]);
    const foundDoc = docsRes?.documents.find((d) => d.id === documentId);
    return {
      graph: graphRes,
      title: foundDoc ? foundDoc.title.replace(/\.pdf$/i, '') : 'Knowledge Map',
    };
  }, [documentId]);

  const { data, loading, error, retry: loadGraph } = useAsyncData(
    fetcher,
    'Could not load the knowledge map.'
  );

  const graph = data?.graph ?? null;
  const docTitle = data?.title ?? 'Knowledge Map';
  const defaultFocusId = useMemo(() => {
    if (!graph || graph.nodes.length === 0) return null;
    return (graph.nodes.find((n) => n.status === 'red') ?? graph.nodes[0]).id;
  }, [graph]);
  const selectedNodeId = userSelectedId === undefined ? defaultFocusId : userSelectedId;

  const nodeById = useMemo(() => {
    const map = new Map<number, GraphNode>();
    for (const n of graph?.nodes ?? []) {
      map.set(n.id, n);
    }
    return map;
  }, [graph]);

  const selectedNode = selectedNodeId != null ? nodeById.get(selectedNodeId) ?? null : null;

  const requiresList = useMemo(() => {
    if (!selectedNode || !graph) return [];
    const reqIds = new Set<number>(selectedNode.prerequisite_ids);
    for (const edge of graph.edges) {
      if (edge.to === selectedNode.id) reqIds.add(edge.from);
    }
    return [...reqIds]
      .map((id) => nodeById.get(id))
      .filter((n): n is GraphNode => Boolean(n));
  }, [selectedNode, graph, nodeById]);

  const prerequisiteForList = useMemo(() => {
    if (!selectedNode || !graph) return [];
    const depIds = new Set<number>();
    for (const edge of graph.edges) {
      if (edge.from === selectedNode.id) depIds.add(edge.to);
    }
    for (const n of graph.nodes) {
      if (n.prerequisite_ids.includes(selectedNode.id)) depIds.add(n.id);
    }
    return [...depIds]
      .map((id) => nodeById.get(id))
      .filter((n): n is GraphNode => Boolean(n));
  }, [selectedNode, graph, nodeById]);

  return (
    <AppShell docId={documentId}>
      <div className="flex flex-col min-h-screen">
        {/* Top Bar + Legend */}
        <header className="bg-light-surface dark:bg-dark-surface border-b border-light-border dark:border-dark-border px-4 sm:px-6 py-4 flex items-center justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-4 flex-wrap">
            <div>
              <h1 className="font-headline text-[20px] leading-7 font-semibold">{docTitle}</h1>
              <p className="text-[12px] leading-4 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                Arrows point from prerequisites to advanced concepts
              </p>
            </div>

            <div className="flex items-center gap-2 flex-wrap" aria-label="Mastery status legend">
              <MasteryBadge status="green" showPercent={false} compact />
              <MasteryBadge status="yellow" showPercent={false} compact />
              <MasteryBadge status="red" showPercent={false} compact />
              <MasteryBadge status="untested" showPercent={false} compact />
            </div>
          </div>

          <Button
            variant="primary"
            size="md"
            disabled={!graph || graph.nodes.length === 0}
            onClick={() => navigate(`/quiz/${documentId}`)}
          >
            <Play className="w-4 h-4" aria-hidden="true" />
            Start Quiz
          </Button>
        </header>

        {/* Body */}
        {loading ? (
          <div className="p-6 sm:p-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <Skeleton variant="graph-node" className="w-full" />
            <Skeleton variant="graph-node" className="w-full" />
            <Skeleton variant="graph-node" className="w-full" />
            <Skeleton variant="graph-node" className="w-full" />
            <Skeleton variant="graph-node" className="w-full" />
            <Skeleton variant="graph-node" className="w-full" />
          </div>
        ) : error ? (
          <div className="p-6 sm:p-8 max-w-xl mx-auto w-full">
            <ErrorState message={error} onRetry={loadGraph} />
          </div>
        ) : !graph || graph.nodes.length === 0 ? (
          <div className="p-6 sm:p-8 max-w-xl mx-auto w-full">
            <EmptyState
              icon={Network}
              message="No concepts yet — upload a document to build your knowledge map."
              actionLabel="Upload PDF"
              onAction={() => navigate('/upload')}
            />
          </div>
        ) : (
          <div className="flex-1 flex flex-col lg:flex-row relative">
            <div className="flex-1 min-w-0">
              <KnowledgeMapGraph
                nodes={graph.nodes}
                edges={graph.edges}
                selectedNodeId={selectedNodeId}
                activeHighlightId={hoveredNodeId}
                onSelectNode={(id) => setUserSelectedId(id)}
                onHighlightNode={(id) => setHoveredNodeId(id)}
              />
            </div>

            {/* Side Panel (Desktop) / Bottom Sheet (Mobile) */}
            {selectedNode && (
              <aside
                aria-label="Selected concept details"
                className="fixed inset-x-0 bottom-16 z-40 max-h-[65vh] overflow-y-auto rounded-t-lg lg:static lg:z-auto lg:max-h-none lg:rounded-none lg:w-80 shrink-0 bg-light-surface/95 dark:bg-dark-surface/95 backdrop-blur-md border-t lg:border-t-0 lg:border-l border-light-border dark:border-dark-border p-5 flex flex-col justify-between gap-5 shadow-xl lg:shadow-none"
              >
                <div className="flex flex-col gap-4">
                  <div className="flex items-start justify-between gap-2">
                    <h2 className="font-headline text-[20px] leading-7 font-semibold">
                      {selectedNode.name}
                    </h2>
                    <Button
                      variant="icon"
                      size="sm"
                      aria-label="Close concept panel"
                      onClick={() => setUserSelectedId(null)}
                    >
                      <X className="w-4 h-4" aria-hidden="true" />
                    </Button>
                  </div>

                  <div>
                    <MasteryBadge status={selectedNode.status} mastery={selectedNode.mastery} />
                  </div>

                  <p className="text-[15px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    {selectedNode.description}
                  </p>

                  {/* Requires */}
                  <div className="flex flex-col gap-2 pt-3 border-t border-light-border dark:border-dark-border">
                    <span className="text-[13px] leading-[18px] font-medium">Requires</span>
                    {requiresList.length > 0 ? (
                      <div className="flex flex-wrap gap-1.5">
                        {requiresList.map((req) => (
                          <button
                            key={req.id}
                            type="button"
                            onClick={() => setUserSelectedId(req.id)}
                            className="px-2.5 py-1 rounded-full bg-light-surface-alt dark:bg-dark-surface-alt border border-light-border dark:border-dark-border hover:border-accent-indigo text-[12px] leading-4 font-medium transition-colors duration-state-change cursor-pointer"
                          >
                            {req.name}
                          </button>
                        ))}
                      </div>
                    ) : (
                      <span className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                        Foundational concept (no prerequisites)
                      </span>
                    )}
                  </div>

                  {/* Prerequisite for */}
                  <div className="flex flex-col gap-2 pt-3 border-t border-light-border dark:border-dark-border">
                    <span className="text-[13px] leading-[18px] font-medium">Prerequisite for</span>
                    {prerequisiteForList.length > 0 ? (
                      <div className="flex flex-wrap gap-1.5">
                        {prerequisiteForList.map((dep) => (
                          <button
                            key={dep.id}
                            type="button"
                            onClick={() => setUserSelectedId(dep.id)}
                            className="px-2.5 py-1 rounded-full bg-light-surface-alt dark:bg-dark-surface-alt border border-light-border dark:border-dark-border hover:border-accent-indigo text-[12px] leading-4 font-medium transition-colors duration-state-change cursor-pointer"
                          >
                            {dep.name}
                          </button>
                        ))}
                      </div>
                    ) : (
                      <span className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                        Capstone topic in this chapter
                      </span>
                    )}
                  </div>
                </div>

                <div className="flex flex-col gap-2 pt-3 border-t border-light-border dark:border-dark-border">
                  <Button
                    variant="primary"
                    size="md"
                    onClick={() => navigate(`/quiz/${documentId}?concept=${selectedNode.id}`)}
                  >
                    Practice this concept
                  </Button>
                  <Button
                    variant="secondary"
                    size="md"
                    onClick={() => navigate(`/quiz/${documentId}`)}
                  >
                    Start Quiz
                  </Button>
                </div>
              </aside>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
