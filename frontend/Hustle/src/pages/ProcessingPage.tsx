import { CheckCircle2, Circle, Loader2 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { AppShell } from '../components/AppShell';
import { Card } from '../components/Card';
import { ProgressBar } from '../components/ProgressBar';
import { ProgressRing } from '../components/ProgressRing';
import { ErrorState } from '../components/States';
import { ApiError, documentStatus } from '../lib/api';
import type { DocumentStatusResponse } from '../lib/types';

const STEPS = [
  'Reading PDF',
  'Finding concepts',
  'Mapping prerequisites',
  'Preparing questions',
  'Ready',
] as const;

export function ProcessingPage() {
  const { docId } = useParams<{ docId: string }>();
  const documentId = Number(docId) || 1;
  const navigate = useNavigate();

  const [statusData, setStatusData] = useState<DocumentStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attemptKey, setAttemptKey] = useState(0);

  useEffect(() => {
    let active = true;
    let redirectTimer: number | undefined;

    async function poll() {
      try {
        const res = await documentStatus(documentId);
        if (!active) return;
        setError(null);
        setStatusData(res);

        if (res.status === 'ready') {
          window.clearInterval(intervalId);
          redirectTimer = window.setTimeout(() => {
            if (active) {
              navigate(`/map/${documentId}`, { replace: true });
            }
          }, 500);
        } else if (res.status === 'failed') {
          window.clearInterval(intervalId);
          setError(res.error_message ?? 'Something went wrong while analyzing your PDF.');
        }
      } catch (err) {
        if (!active) return;
        window.clearInterval(intervalId);
        setError(
          err instanceof ApiError ? err.message : 'Unable to check processing status.'
        );
      }
    }

    void poll();
    const intervalId = window.setInterval(() => {
      void poll();
    }, 2000);

    return () => {
      active = false;
      window.clearInterval(intervalId);
      if (redirectTimer !== undefined) {
        window.clearTimeout(redirectTimer);
      }
    };
  }, [documentId, navigate, attemptKey]);

  const pct = Math.round((statusData?.progress ?? 0.15) * 100);
  const activeStepIdx = Math.max(
    0,
    STEPS.findIndex((step) => step === statusData?.step)
  );

  return (
    <AppShell docId={documentId}>
      <div className="p-4 sm:p-8 flex flex-col items-center justify-center min-h-[calc(100vh-4rem)]">
        {error ? (
          <div className="w-full max-w-md flex flex-col gap-3">
            <ErrorState
              title="Analysis interrupted"
              message={error}
              onRetry={() => {
                setError(null);
                setAttemptKey((k) => k + 1);
              }}
            />
            <button
              type="button"
              onClick={() => navigate('/upload')}
              className="text-[13px] font-medium text-light-on-surface-muted dark:text-dark-on-surface-muted hover:text-light-on-surface dark:hover:text-dark-on-surface py-2 cursor-pointer"
            >
              Upload a different PDF
            </button>
          </div>
        ) : (
          <Card className="w-full max-w-md p-6 sm:p-8 shadow-lg flex flex-col items-center gap-6">
            <ProgressRing value={pct} label={`Processing ${pct}%`} />

            <div className="w-full flex flex-col gap-2 text-center">
              <h1 className="font-headline text-[20px] leading-7 font-semibold">
                Building your knowledge map
              </h1>
              <p className="text-[13px] leading-[18px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
                This usually takes under a minute.
              </p>
              <ProgressBar value={pct} label="Document processing progress" className="mt-1" />
            </div>

            <ol className="w-full flex flex-col gap-3 pt-4 border-t border-light-border dark:border-dark-border">
              {STEPS.map((label, idx) => {
                const isDone = statusData?.status === 'ready' || idx < activeStepIdx;
                const isCurrent = statusData?.status !== 'ready' && idx === activeStepIdx;

                return (
                  <li key={label} className="flex items-center gap-3 text-[15px] leading-6">
                    {isDone ? (
                      <CheckCircle2 className="w-5 h-5 text-mastered shrink-0" aria-hidden="true" />
                    ) : isCurrent ? (
                      <Loader2
                        className="w-5 h-5 text-accent-indigo animate-spin shrink-0"
                        aria-hidden="true"
                      />
                    ) : (
                      <Circle
                        className="w-5 h-5 text-untested/50 shrink-0"
                        aria-hidden="true"
                      />
                    )}
                    <span
                      className={
                        isCurrent
                          ? 'font-medium text-light-on-primary-tint dark:text-dark-on-primary-tint'
                          : isDone
                            ? 'font-medium text-light-on-surface dark:text-dark-on-surface'
                            : 'text-light-on-surface-muted dark:text-dark-on-surface-muted'
                      }
                    >
                      {label}
                    </span>
                  </li>
                );
              })}
            </ol>
          </Card>
        )}
      </div>
    </AppShell>
  );
}
