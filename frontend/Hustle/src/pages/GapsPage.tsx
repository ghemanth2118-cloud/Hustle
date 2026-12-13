import { CheckCircle2, CornerDownRight } from 'lucide-react';
import { useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { AppShell } from '../components/AppShell';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { MasteryBadge } from '../components/MasteryBadge';
import { Skeleton } from '../components/Skeleton';
import { EmptyState, ErrorState } from '../components/States';
import { gaps as fetchGaps } from '../lib/api';
import type { MistakeType } from '../lib/types';
import { useAsyncData } from '../lib/useAsyncData';

const MISTAKE_LABELS: Record<MistakeType, string> = {
  conceptual: 'Conceptual mistake',
  calculation: 'Calculation error',
  careless: 'Careless slip',
  misread: 'Misread prompt',
};

export function GapsPage() {
  const { docId } = useParams<{ docId: string }>();
  const documentId = Number(docId) || 1;
  const navigate = useNavigate();

  const fetcher = useCallback(() => fetchGaps(documentId), [documentId]);
  const { data, loading, error, retry: loadGaps } = useAsyncData(
    fetcher,
    'Could not load your gap analysis.'
  );

  return (
    <AppShell docId={documentId}>
      <div className="p-4 sm:p-8 max-w-4xl w-full mx-auto flex flex-col gap-6">
        <header className="flex flex-col gap-1">
          <h1 className="font-headline text-[24px] sm:text-[28px] leading-8 sm:leading-9 font-semibold">
            Where your understanding breaks
          </h1>
          <p className="text-[15px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
            Weak concepts and the prerequisite root causes holding them back.
          </p>
        </header>

        {loading ? (
          <div className="flex flex-col gap-4">
            <Skeleton variant="card" className="h-36" />
            <Skeleton variant="card" className="h-36" />
          </div>
        ) : error ? (
          <ErrorState message={error} onRetry={loadGaps} />
        ) : !data || data.gaps.length === 0 ? (
          <EmptyState
            icon={CheckCircle2}
            tone="success"
            message="No weak concepts right now"
            actionLabel="Back to Dashboard"
            onAction={() => navigate('/dashboard')}
          />
        ) : (
          <div className="flex flex-col gap-4">
            {data.gaps.map((gap) => {
              const isRootItself = gap.root_cause === null;
              return (
                <Card
                  key={gap.concept_id}
                  className={`p-5 sm:p-6 flex flex-col gap-4 ${
                    isRootItself ? 'border-2 border-weak/60' : ''
                  }`}
                >
                  <div className="flex items-center justify-between gap-3 flex-wrap">
                    <div className="flex items-center gap-3 flex-wrap">
                      <h2 className="font-headline text-[20px] leading-7 font-semibold break-words">
                        {gap.name}
                      </h2>
                      <MasteryBadge status={gap.status} mastery={gap.mastery} />
                    </div>

                    <div className="flex items-center gap-2 flex-wrap">
                      {gap.mistake_type && (
                        <span className="px-2.5 py-1 rounded-full bg-light-surface-alt dark:bg-dark-surface-alt border border-light-border dark:border-dark-border text-[12px] leading-4 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                          {MISTAKE_LABELS[gap.mistake_type] ?? gap.mistake_type}
                        </span>
                      )}
                      {isRootItself && (
                        <span className="px-2.5 py-1 rounded-full bg-weak/15 text-light-weak dark:text-weak text-[12px] leading-4 font-medium">
                          This is the root cause
                        </span>
                      )}
                    </div>
                  </div>

                  {gap.root_cause && (
                    <div className="flex items-center gap-2 text-[14px] flex-wrap">
                      <CornerDownRight className="w-4 h-4 text-weak shrink-0" aria-hidden="true" />
                      <span className="text-light-on-surface-muted dark:text-dark-on-surface-muted">
                        Root cause:
                      </span>
                      <span className="px-2.5 py-0.5 rounded-full bg-weak/15 text-light-weak dark:text-weak text-[13px] font-medium tabular-nums">
                        {gap.root_cause.name} ({Math.round(gap.root_cause.mastery * 100)}%)
                      </span>
                    </div>
                  )}

                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-3 border-t border-light-border dark:border-dark-border">
                    <p className="text-[15px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                      {gap.suggested_action}
                    </p>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => navigate(`/quiz/${documentId}?concept=${gap.concept_id}`)}
                      className="shrink-0"
                    >
                      Practice
                    </Button>
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </AppShell>
  );
}
