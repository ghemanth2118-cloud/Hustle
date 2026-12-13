import { BookOpen, CheckCircle2, Compass, Lightbulb, Sparkles, X } from 'lucide-react';
import { useCallback, useState } from 'react';
import { completeConcept, conceptGuide } from '../lib/api';
import { useToast } from '../lib/toastContext';
import { useAsyncData } from '../lib/useAsyncData';
import { Button } from './Button';
import { Card } from './Card';
import { MasteryBadge } from './MasteryBadge';
import { Skeleton } from './Skeleton';
import { ErrorState } from './States';

export interface ConceptGuideModalProps {
  conceptId: number;
  onClose: () => void;
  onSelectConcept: (id: number) => void;
  onPracticeConcept: (id: number) => void;
  onCompleted: (conceptId: number) => void;
}

export function ConceptGuideModal({
  conceptId,
  onClose,
  onSelectConcept,
  onPracticeConcept,
  onCompleted,
}: ConceptGuideModalProps) {
  const { showToast } = useToast();
  const [marking, setMarking] = useState(false);

  const fetcher = useCallback(() => conceptGuide(conceptId), [conceptId]);
  const { data, loading, error, setData, retry } = useAsyncData(
    fetcher,
    'Could not load the learning guide.'
  );

  async function handleComplete() {
    if (!data || marking) return;
    setMarking(true);
    try {
      const res = await completeConcept(conceptId);
      setData({ ...data, completed: res.completed, learning_status: res.learning_status });
      onCompleted(conceptId);
      showToast({ message: `Marked "${data.name}" completed.`, variant: 'success' });
    } catch {
      showToast({ message: 'Could not mark concept completed.', variant: 'error' });
    } finally {
      setMarking(false);
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Detailed learning guide"
      className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-3 sm:p-6"
      onClick={onClose}
    >
      <Card
        className="w-full max-w-3xl max-h-[90vh] flex flex-col overflow-hidden shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-5 py-4 border-b border-light-border dark:border-dark-border flex items-start justify-between gap-3">
          <div className="flex flex-col gap-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-light-primary-tint dark:bg-dark-primary-tint text-light-on-primary-tint dark:text-dark-on-primary-tint text-[12px] font-medium">
                <BookOpen className="w-3.5 h-3.5" aria-hidden="true" />
                {data?.unit_name ?? 'Learning Guide'}
              </span>
              {data?.source_page != null && (
                <span className="text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  Source: Page {data.source_page}
                </span>
              )}
              {data && (
                <MasteryBadge status={data.status} mastery={data.mastery} compact />
              )}
            </div>
            <h2 className="font-headline text-[22px] leading-7 font-semibold break-words">
              {data?.name ?? 'Loading concept...'}
            </h2>
          </div>

          <Button variant="icon" size="sm" aria-label="Close guide" onClick={onClose}>
            <X className="w-4 h-4" aria-hidden="true" />
          </Button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5 flex flex-col gap-5">
          {loading ? (
            <div className="flex flex-col gap-3">
              <Skeleton variant="text" className="w-48" />
              <Skeleton variant="card" className="h-28" />
              <Skeleton variant="card" className="h-36" />
            </div>
          ) : error ? (
            <ErrorState message={error} onRetry={retry} />
          ) : !data ? null : (
            <>
              {data.guide.source_vs_ai_note && (
                <div className="rounded-md border border-light-border dark:border-dark-border bg-light-surface-alt dark:bg-dark-surface-alt px-3.5 py-2.5 text-[12px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted flex items-start gap-2">
                  <Sparkles className="w-4 h-4 text-accent-indigo shrink-0 mt-0.5" aria-hidden="true" />
                  <span>{data.guide.source_vs_ai_note}</span>
                </div>
              )}

              <section className="flex flex-col gap-1.5">
                <h3 className="font-headline text-[16px] font-semibold">Introduction</h3>
                <p className="text-[14px] leading-6 text-light-on-surface dark:text-dark-on-surface">
                  {data.guide.introduction}
                </p>
              </section>

              <section className="flex flex-col gap-1.5">
                <h3 className="font-headline text-[16px] font-semibold">Detailed Explanation</h3>
                <p className="text-[14px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  {data.guide.detailed_explanation}
                </p>
              </section>

              <section className="flex flex-col gap-1.5">
                <h3 className="font-headline text-[16px] font-semibold">Why It Matters</h3>
                <p className="text-[14px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  {data.guide.importance}
                </p>
              </section>

              {/* Prerequisites & Downstream navigation */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="rounded-md border border-light-border dark:border-dark-border p-3.5 flex flex-col gap-2">
                  <span className="text-[13px] font-semibold">Prerequisites</span>
                  {data.prerequisites.length > 0 ? (
                    <div className="flex flex-wrap gap-1.5">
                      {data.prerequisites.map((p) => (
                        <button
                          key={p.id}
                          type="button"
                          onClick={() => onSelectConcept(p.id)}
                          className="px-2.5 py-1 rounded-full bg-light-surface-alt dark:bg-dark-surface-alt border border-light-border dark:border-dark-border hover:border-accent-indigo text-[12px] font-medium cursor-pointer"
                        >
                          {p.name}
                        </button>
                      ))}
                    </div>
                  ) : (
                    <span className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                      {data.guide.prerequisites_summary.join(', ')}
                    </span>
                  )}
                </div>

                <div className="rounded-md border border-light-border dark:border-dark-border p-3.5 flex flex-col gap-2">
                  <span className="text-[13px] font-semibold">Unlocks Next</span>
                  {data.downstream.length > 0 ? (
                    <div className="flex flex-wrap gap-1.5">
                      {data.downstream.map((d) => (
                        <button
                          key={d.id}
                          type="button"
                          onClick={() => onSelectConcept(d.id)}
                          className="px-2.5 py-1 rounded-full bg-light-surface-alt dark:bg-dark-surface-alt border border-light-border dark:border-dark-border hover:border-accent-indigo text-[12px] font-medium cursor-pointer"
                        >
                          {d.name}
                        </button>
                      ))}
                    </div>
                  ) : (
                    <span className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                      Capstone topic in this unit
                    </span>
                  )}
                </div>
              </div>

              <section className="flex flex-col gap-2">
                <h3 className="font-headline text-[16px] font-semibold">Step-by-Step Working</h3>
                <ol className="list-decimal pl-5 flex flex-col gap-1.5 text-[14px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  {data.guide.step_by_step.map((step, i) => (
                    <li key={i}>{step}</li>
                  ))}
                </ol>
              </section>

              <section className="flex flex-col gap-2">
                <h3 className="font-headline text-[16px] font-semibold">Key Formulas & Rules</h3>
                <div className="flex flex-col gap-2">
                  {data.guide.formulas.map((f, i) => (
                    <div
                      key={i}
                      className="rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background p-3"
                    >
                      <div className="font-mono text-[13px] font-semibold text-accent-indigo">
                        {f.formula}
                      </div>
                      <div className="text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted mt-1">
                        {f.meaning}
                      </div>
                    </div>
                  ))}
                </div>
              </section>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <section className="flex flex-col gap-1.5">
                  <h3 className="font-headline text-[16px] font-semibold">Real-World Applications</h3>
                  <ul className="list-disc pl-5 flex flex-col gap-1 text-[13px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    {data.guide.real_world_applications.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                </section>

                <section className="flex flex-col gap-1.5">
                  <h3 className="font-headline text-[16px] font-semibold">Practical Examples</h3>
                  <ul className="list-disc pl-5 flex flex-col gap-1 text-[13px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    {data.guide.practical_examples.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                </section>
              </div>

              <section className="flex flex-col gap-2">
                <h3 className="font-headline text-[16px] font-semibold">Solved Examples</h3>
                {data.guide.solved_examples.map((ex, i) => (
                  <div
                    key={i}
                    className="rounded-md border border-light-border dark:border-dark-border p-3.5 flex flex-col gap-1.5 text-[13px]"
                  >
                    <div className="font-medium">{ex.problem}</div>
                    <div className="text-light-on-surface-muted dark:text-dark-on-surface-muted">
                      {ex.solution}
                    </div>
                  </div>
                ))}
              </section>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <section className="flex flex-col gap-1.5">
                  <h3 className="font-headline text-[16px] font-semibold text-light-weak dark:text-weak">
                    Common Mistakes
                  </h3>
                  <ul className="list-disc pl-5 flex flex-col gap-1 text-[13px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    {data.guide.common_mistakes.map((m, i) => (
                      <li key={i}>{m}</li>
                    ))}
                  </ul>
                </section>

                <section className="flex flex-col gap-1.5">
                  <h3 className="font-headline text-[16px] font-semibold">Frequently Confused</h3>
                  <ul className="flex flex-col gap-1.5 text-[13px] leading-5 text-light-on-surface-muted dark:text-dark-on-surface-muted">
                    {data.guide.confused_concepts.map((c, i) => (
                      <li key={i}>
                        <strong className="text-light-on-surface dark:text-dark-on-surface">
                          {c.concept}:
                        </strong>{' '}
                        {c.distinction}
                      </li>
                    ))}
                  </ul>
                </section>
              </div>

              <section className="rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background p-4 flex flex-col gap-2">
                <h3 className="font-headline text-[15px] font-semibold flex items-center gap-1.5">
                  <Lightbulb className="w-4 h-4 text-accent-cyan" aria-hidden="true" />
                  Key Points & Short Revision Notes
                </h3>
                <ul className="list-disc pl-5 flex flex-col gap-1 text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  {[...data.guide.key_points, ...data.guide.revision_notes].map((kp, i) => (
                    <li key={i}>{kp}</li>
                  ))}
                </ul>
              </section>

              <section className="flex flex-col gap-1.5">
                <h3 className="font-headline text-[15px] font-semibold flex items-center gap-1.5">
                  <Compass className="w-4 h-4 text-accent-indigo" aria-hidden="true" />
                  Practice Prompts
                </h3>
                <ul className="list-disc pl-5 flex flex-col gap-1 text-[13px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  {data.guide.practice_questions.map((pq, i) => (
                    <li key={i}>{pq}</li>
                  ))}
                </ul>
              </section>
            </>
          )}
        </div>

        {/* Footer */}
        {data && (
          <div className="px-5 py-3.5 border-t border-light-border dark:border-dark-border flex flex-wrap items-center justify-between gap-3 bg-light-surface dark:bg-dark-surface">
            <Button
              variant="secondary"
              size="sm"
              loading={marking}
              disabled={data.completed}
              onClick={handleComplete}
            >
              <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
              {data.completed ? 'Completed' : 'Mark concept completed'}
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                onClose();
                onPracticeConcept(data.concept_id);
              }}
            >
              Practice this concept
            </Button>
          </div>
        )}
      </Card>
    </div>
  );
}

