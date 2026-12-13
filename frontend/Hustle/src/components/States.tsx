import { AlertTriangle } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { Button } from './Button';
import { Card } from './Card';

export interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
  retryLabel?: string;
}

export function ErrorState({
  title = 'Something went wrong',
  message,
  onRetry,
  retryLabel = 'Retry',
}: ErrorStateProps) {
  return (
    <Card
      role="alert"
      className="border-weak/50 p-8 md:p-12 flex flex-col items-center text-center gap-4"
    >
      <div className="w-12 h-12 rounded-full bg-weak/15 text-light-weak dark:text-weak flex items-center justify-center">
        <AlertTriangle className="w-6 h-6" aria-hidden="true" />
      </div>
      <div className="flex flex-col gap-1 max-w-md">
        <h2 className="font-headline text-[20px] leading-7 font-semibold">{title}</h2>
        <p className="text-[15px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
          {message}
        </p>
      </div>
      {onRetry && (
        <Button variant="secondary" onClick={onRetry}>
          {retryLabel}
        </Button>
      )}
    </Card>
  );
}

export interface EmptyStateProps {
  icon: LucideIcon;
  message: string;
  actionLabel?: string;
  onAction?: () => void;
  tone?: 'neutral' | 'success';
}

export function EmptyState({
  icon: Icon,
  message,
  actionLabel,
  onAction,
  tone = 'neutral',
}: EmptyStateProps) {
  const iconTone =
    tone === 'success'
      ? 'bg-mastered/15 text-light-mastered dark:text-mastered'
      : 'bg-light-surface-alt dark:bg-dark-surface-alt text-light-on-surface-muted dark:text-dark-on-surface-muted';

  return (
    <Card className="p-8 md:p-12 flex flex-col items-center text-center gap-4">
      <div className={`w-12 h-12 rounded-full flex items-center justify-center ${iconTone}`}>
        <Icon className="w-6 h-6" aria-hidden="true" />
      </div>
      <p className="text-[16px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted max-w-md">
        {message}
      </p>
      {actionLabel && onAction && (
        <Button variant="primary" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
    </Card>
  );
}
