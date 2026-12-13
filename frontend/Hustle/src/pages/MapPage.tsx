import {
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  GitFork,
  ListOrdered,
  Network,
  Play,
  Search,
  X,
} from 'lucide-react';
import { useCallback, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { AppShell } from '../components/AppShell';
import { Button } from '../components/Button';
import { ConceptGuideModal } from '../components/ConceptGuideModal';
import { KnowledgeMapGraph } from '../components/KnowledgeMapGraph';
import type { GraphLayoutMode } from '../components/KnowledgeMapGraph';
import { MasteryBadge } from '../components/MasteryBadge';
import { Skeleton } from '../components/Skeleton';
import { EmptyState, ErrorState } from '../components/States';
import { completeConcept, documentGraph, listDocuments } from '../lib/api';
import { useToast } from '../lib/toastContext';
import type { GraphNode, LearningStatus, MasteryStatus } from '../lib/types';
import { useAsyncData } from '../lib/useAsyncData';

export function MapPage() {
  const { docId } = useParams<{ docId: string }>();
  const documentId = Number(docId) || 1;
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [layoutMode, setLayoutMode] = useState<GraphLayoutMode>('branched');
  const [searchQuery, setSearchQuery] = useState('');
  const [unitFilter, setUnitFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<'all' | MasteryStatus>('all');
  const [learningFilter, setLearningFilter] = useState<'all' | LearningStatus>('all');
  const [collapsedUnits, setCollapsedUnits] = useState<Set<string>>(new Set());

  const [userSelectedId, setUserSelectedId] = useState<number | null | undefined>(undefined);
  const [hoveredNodeId, setHoveredNodeId] = useState<number | null>(null);
  const [guideConceptId, setGuideConceptId] = useState<number | null>(null);
  const [markingComplete, setMarkingComplete] = useState(false);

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

  const { data, loading, error, setData, retry: loadGraph } = useAsyncData(
    fetcher,
    'Could not load the knowledge map.'
  );

  const graph = data?.graph ?? null;
  const docTitle = data?.title ?? 'Knowledge Map';

  const unitNames = useMemo(() => {
    const set = new Set<string>();
    for (const n of graph?.nodes ?? []) {
      if (n.unit_name) set.add(n.unit_name);
    }
    return [...set];
  }, [graph]);

  const filteredNodes = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return (graph?.nodes ?? []).filter((n) => {
      const unit = n.unit_name || 'Chapter Concepts';
      if (collapsedUnits.has(unit)) return false;
      if (unitFilter !== 'all' && unit !== unitFilter) return false;
      if (statusFilter !== 'all' && n.status !== statusFilter) return false;
      if (learningFilter !== 'all' && n.learning_status !== learningFilter) return false;
      if (q && !n.name.toLowerCase().includes(q) && !n.description.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });
  }, [graph, searchQuery, unitFilter, statusFilter, learningFilter, collapsedUnits]);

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

  function markNodeCompletedInState(conceptId: number) {
    setData((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        graph: {
          ...prev.graph,
          nodes: prev.graph.nodes.map((n) =>
            n.id === conceptId
              ? {
                  ...n,
                  completed: true,
                  learning_status: n.attempts > 0 && n.mastery < 0.5 ? 'needs_revision' : 'completed',
                }
              : n
          ),
        },
      };
    });
  }

  async function handleQuickComplete(conceptId: number, name: string) {
    setMarkingComplete(true);
    try {
      await completeConcept(conceptId);
      markNodeCompletedInState(conceptId);
      showToast({ message: `Marked "${name}" completed.`, variant: 'success' });
    } catch {
      showToast({ message: 'Could not mark concept completed.', variant: 'error' });
    } finally {
      setMarkingComplete(false);
    }
  }

  function toggleUnitCollapse(unit: string) {
    setCollapsedUnits((prev) => {
      const next = new Set(prev);
      if (next.has(unit)) next.delete(unit);
      else next.add(unit);
      return next;
    });
  }

  return (
    <AppShell docId={documentId}>
      <div className="flex flex-col min-h-screen">
        {/* Top Bar + Legend */}
        <header className="bg-light-surface dark:bg-dark-surface border-b border-light-border dark:border-dark-border px-4 sm:px-6 py-3.5 flex flex-col gap-3">
          <div className="flex items-center justify-between gap-4 flex-wrap">
            <div className="flex items-center gap-4 flex-wrap">
              <div>
                <h1 className="font-headline text-[20px] leading-7 font-semibold">{docTitle}</h1>
                <p className="text-[12px] leading-4 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  Click any concept for details · Double-click to open Learning Guide
                </p>
              </div>

              <div className="flex items-center gap-2 flex-wrap" aria-label="Mastery status legend">
                <MasteryBadge status="green" showPercent={false} compact />
                <MasteryBadge status="yellow" showPercent={false} compact />
                <MasteryBadge status="red" showPercent={false} compact />
                <MasteryBadge status="untested" showPercent={false} compact />
              </div>
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              {/* Layout Toggle */}
              <div className="inline-flex rounded-md border border-light-border dark:border-dark-border p-0.5 bg-light-background dark:bg-dark-background">
                <button
                  type="button"
                  onClick={() => setLayoutMode('branched')}
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-sm text-[12px] font-medium cursor-pointer ${
                    layoutMode === 'branched'
                      ? 'bg-light-primary dark:bg-dark-primary text-white'
                      : 'text-light-on-surface-muted dark:text-dark-on-surface-muted'
                  }`}
                >
                  <GitFork className="w-3.5 h-3.5" aria-hidden="true" />
                  Branched Map
                </button>
                <button
                  type="button"
                  onClick={() => setLayoutMode('roadmap')}
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-sm text-[12px] font-medium cursor-pointer ${
                    layoutMode === 'roadmap'
                      ? 'bg-light-primary dark:bg-dark-primary text-white'
                      : 'text-light-on-surface-muted dark:text-dark-on-surface-muted'
                  }`}
                >
                  <ListOrdered className="w-3.5 h-3.5" aria-hidden="true" />
                  Roadmap
                </button>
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
            </div>
          </div>

          {/* Search & Filters Bar */}
          {graph && graph.nodes.length > 0 && (
            <div className="flex items-center gap-2.5 flex-wrap">
              <div className="relative flex-1 min-w-[200px] max-w-xs">
                <Search
                  className="w-4 h-4 text-light-on-surface-muted dark:text-dark-on-surface-muted absolute left-2.5 top-1/2 -translate-y-1/2"
                  aria-hidden="true"
                />
                <input
                  type="search"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search concepts..."
                  aria-label="Search concepts"
                  className="w-full h-8 pl-8 pr-3 rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background text-[13px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo"
                />
              </div>

              {unitNames.length > 0 && (
                <select
                  aria-label="Filter by unit"
                  value={unitFilter}
                  onChange={(e) => setUnitFilter(e.target.value)}
                  className="h-8 px-2.5 rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background text-[12px]"
                >
                  <option value="all">All units</option>
                  {unitNames.map((u) => (
                    <option key={u} value={u}>
                      {u}
                    </option>
                  ))}
                </select>
              )}

              <select
                aria-label="Filter by mastery"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value as 'all' | MasteryStatus)}
                className="h-8 px-2.5 rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background text-[12px]"
              >
                <option value="all">All mastery</option>
                <option value="green">Mastered</option>
                <option value="yellow">Learning</option>
                <option value="red">Weak</option>
                <option value="untested">Not tested</option>
              </select>

              <select
                aria-label="Filter by completion"
                value={learningFilter}
                onChange={(e) => setLearningFilter(e.target.value as 'all' | LearningStatus)}
                className="h-8 px-2.5 rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background text-[12px]"
              >
                <option value="all">All statuses</option>
                <option value="not_started">Not started</option>
                <option value="in_progress">In progress</option>
                <option value="completed">Completed</option>
                <option value="needs_revision">Needs revision</option>
              </select>

              {/* Expand / Collapse Unit Pills */}
              {unitNames.length > 1 && (
                <div className="flex items-center gap-1.5 flex-wrap">
                  {unitNames.map((u) => {
                    const isCollapsed = collapsedUnits.has(u);
                    return (
                      <button
                        key={u}
                        type="button"
                        onClick={() => toggleUnitCollapse(u)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-md border border-light-border dark:border-dark-border bg-light-surface-alt dark:bg-dark-surface-alt text-[11px] font-medium cursor-pointer hover:border-accent-indigo"
                      >
                        {isCollapsed ? (
                          <ChevronRight className="w-3 h-3" aria-hidden="true" />
                        ) : (
                          <ChevronDown className="w-3 h-3" aria-hidden="true" />
                        )}
                        {u}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          )}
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
          <div className="p-6 sm:p-8 max-w-xl w-full mx-auto">
            <ErrorState message={error} onRetry={loadGraph} />
          </div>
        ) : !graph || graph.nodes.length === 0 ? (
          <div className="p-6 sm:p-8 max-w-xl w-full mx-auto">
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
              {filteredNodes.length === 0 ? (
                <div className="p-8 max-w-md w-full mx-auto">
                  <EmptyState
                    icon={Search}
                    message="No concepts match your current search or filter."
                    actionLabel="Clear filters"
                    onAction={() => {
                      setSearchQuery('');
                      setUnitFilter('all');
                      setStatusFilter('all');
                      setLearningFilter('all');
                      setCollapsedUnits(new Set());
                    }}
                  />
                </div>
              ) : (
                <KnowledgeMapGraph
                  nodes={filteredNodes}
                  edges={graph.edges}
                  layoutMode={layoutMode}
                  selectedNodeId={selectedNodeId}
                  activeHighlightId={hoveredNodeId}
                  onSelectNode={(id) => setUserSelectedId(id)}
                  onOpenGuide={(id) => setGuideConceptId(id)}
                  onHighlightNode={(id) => setHoveredNodeId(id)}
                />
              )}
            </div>

            {/* Side Panel (Desktop) / Bottom Sheet (Mobile) */}
            {selectedNode && (
              <aside
                aria-label="Selected concept details"
                className="fixed inset-x-0 bottom-16 z-40 max-h-[65vh] overflow-y-auto rounded-t-lg lg:static lg:z-auto lg:max-h-none lg:rounded-none lg:w-80 shrink-0 bg-light-surface/95 dark:bg-dark-surface/95 backdrop-blur-md border-t lg:border-t-0 lg:border-l border-light-border dark:border-dark-border p-5 flex flex-col justify-between gap-5 shadow-xl lg:shadow-none"
              >
                <div className="flex flex-col gap-4">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      {selectedNode.unit_name && (
                        <div className="text-[11px] font-medium text-accent-indigo truncate">
                          {selectedNode.unit_name}
                          {selectedNode.source_page != null ? ` · p.${selectedNode.source_page}` : ''}
                        </div>
                      )}
                      <h2 className="font-headline text-[20px] leading-7 font-semibold break-words">
                        {selectedNode.name}
                      </h2>
                    </div>
                    <Button
                      variant="icon"
                      size="sm"
                      aria-label="Close concept panel"
                      onClick={() => setUserSelectedId(null)}
                    >
                      <X className="w-4 h-4" aria-hidden="true" />
                    </Button>
                  </div>

                  <div className="flex items-center gap-2 flex-wrap">
                    <MasteryBadge status={selectedNode.status} mastery={selectedNode.mastery} />
                    {selectedNode.accuracy != null && (
                      <span className="text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                        Accuracy: {selectedNode.accuracy}%
                      </span>
                    )}
                  </div>

                  <p className="text-[14px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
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
                    onClick={() => setGuideConceptId(selectedNode.id)}
                  >
                    <BookOpen className="w-4 h-4" aria-hidden="true" />
                    Open Learning Guide
                  </Button>
                  <Button
                    variant="secondary"
                    size="md"
                    onClick={() => navigate(`/quiz/${documentId}?concept=${selectedNode.id}`)}
                  >
                    Practice this concept
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    loading={markingComplete}
                    disabled={Boolean(selectedNode.completed)}
                    onClick={() => handleQuickComplete(selectedNode.id, selectedNode.name)}
                  >
                    <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
                    {selectedNode.completed ? 'Completed' : 'Mark completed'}
                  </Button>
                </div>
              </aside>
            )}
          </div>
        )}
      </div>

      {guideConceptId != null && (
        <ConceptGuideModal
          conceptId={guideConceptId}
          onClose={() => setGuideConceptId(null)}
          onSelectConcept={(cid) => {
            setUserSelectedId(cid);
            setGuideConceptId(cid);
          }}
          onPracticeConcept={(cid) => navigate(`/quiz/${documentId}?concept=${cid}`)}
          onCompleted={markNodeCompletedInState}
        />
      )}
    </AppShell>
  );
}
