import { Calendar, Check, Clock, Flame } from 'lucide-react';
import { useCallback, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AppShell } from '../components/AppShell';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { MasteryBadge } from '../components/MasteryBadge';
import { Skeleton } from '../components/Skeleton';
import { EmptyState, ErrorState } from '../components/States';
import { ApiError, completeRevision, revision } from '../lib/api';
import { useToast } from '../lib/toastContext';
import { useAsyncData } from '../lib/useAsyncData';

function formatDueDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

export function RevisionPage() {
  const navigate = useNavigate();
  const { showToast } = useToast();

  const fetcher = useCallback(() => revision(), []);
  const { data, loading, error, setData, retry: loadRevision } = useAsyncData(
    fetcher,
    'Could not load revision schedule.'
  );
  const [completingIds, setCompletingIds] = useState<Set<number>>(new Set());

  async function handleMarkReviewed(conceptId: number, name: string) {
    if (!data) return;
    const previous = data;

    setCompletingIds((prev) => new Set(prev).add(conceptId));
    setData({
      ...data,
      today: data.today.filter((item) => item.concept_id !== conceptId),
    });

    try {
      await completeRevision(conceptId);
      showToast({ message: `Marked "${name}" reviewed.`, variant: 'success' });
      const refreshed = await revision();
      setData(refreshed);
    } catch (err) {
      setData(previous);
      showToast({
        message: err instanceof ApiError ? err.message : 'Could not update revision status.',
        variant: 'error',
      });
    } finally {
      setCompletingIds((prev) => {
        const next = new Set(prev);
        next.delete(conceptId);
        return next;
      });
    }
  }

  return (
    <AppShell>
      <div className="p-4 sm:p-8 max-w-6xl w-full mx-auto flex flex-col gap-6">
        <header className="flex flex-col gap-1">
          <h1 className="font-headline text-[24px] sm:text-[28px] leading-8 sm:leading-9 font-semibold">
            Revision Planner
          </h1>
          <p className="text-[15px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
            Prioritized by root-cause impact and scheduled review intervals.
          </p>
        </header>

        {loading ? (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 flex flex-col gap-3">
              <Skeleton variant="card" className="h-28" />
              <Skeleton variant="card" className="h-28" />
            </div>
            <div className="lg:col-span-5">
              <Skeleton variant="card" className="h-60" />
            </div>
          </div>
        ) : error ? (
          <ErrorState message={error} onRetry={loadRevision} />
        ) : !data ? null : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Today's Tasks */}
            <section className="lg:col-span-7 flex flex-col gap-4" aria-label="Today's revision">
              <div className="flex items-center justify-between">
                <h2 className="font-headline text-[20px] leading-7 font-semibold">Today</h2>
                <span className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                  {data.today.length} {data.today.length === 1 ? 'task' : 'tasks'} due today
                </span>
              </div>

              {data.today.length === 0 ? (
                <EmptyState
                  icon={Flame}
                  tone="success"
                  message="Nothing due today. Enjoy your streak."
                  actionLabel="View Knowledge Map"
                  onAction={() => navigate('/map/1')}
                />
              ) : (
                <div className="flex flex-col gap-3">
                  {data.today.map((item) => (
                    <Card
                      key={item.concept_id}
                      className="p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                    >
                      <div className="flex flex-col gap-2 min-w-0">
                        <div className="flex items-center gap-2.5 flex-wrap">
                          <h3 className="font-headline text-[18px] leading-6 font-semibold break-words">
                            {item.name}
                          </h3>
                          <MasteryBadge status={item.status} mastery={item.mastery} compact />
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-light-surface-alt dark:bg-dark-surface-alt text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                            <Clock className="w-3 h-3" aria-hidden="true" />
                            {item.estimated_minutes} min
                          </span>
                        </div>
                        <p className="text-[14px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                          {item.reason} · Due {formatDueDate(item.due_at)}
                        </p>
                      </div>

                      <Button
                        variant="secondary"
                        size="sm"
                        loading={completingIds.has(item.concept_id)}
                        onClick={() => handleMarkReviewed(item.concept_id, item.name)}
                        className="shrink-0"
                      >
                        <Check className="w-4 h-4" aria-hidden="true" />
                        Mark reviewed
                      </Button>
                    </Card>
                  ))}
                </div>
              )}
            </section>

            {/* Upcoming */}
            <aside className="lg:col-span-5 flex flex-col gap-4" aria-label="Upcoming revision">
              <Card className="p-5 flex flex-col gap-4">
                <div className="flex items-center gap-2">
                  <Calendar className="w-4 h-4 text-accent-indigo" aria-hidden="true" />
                  <h2 className="font-headline text-[20px] leading-7 font-semibold">Upcoming</h2>
                </div>

                {data.upcoming.length === 0 ? (
                  <p className="text-[14px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    No upcoming reviews scheduled yet.
                  </p>
                ) : (
                  <ul className="flex flex-col divide-y divide-light-border dark:divide-dark-border">
                    {data.upcoming.map((item) => (
                      <li
                        key={item.concept_id}
                        className="py-3 first:pt-0 last:pb-0 flex items-center justify-between gap-3"
                      >
                        <div className="min-w-0">
                          <div className="text-[14px] font-medium truncate">{item.name}</div>
                          <div className="text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                            {formatDueDate(item.due_at)} · {item.estimated_minutes} min
                          </div>
                        </div>
                        <MasteryBadge status={item.status} showPercent={false} compact />
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            </aside>
          </div>
        )}
      </div>
    </AppShell>
  );
}
