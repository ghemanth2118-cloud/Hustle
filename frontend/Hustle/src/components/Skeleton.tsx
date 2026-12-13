export interface SkeletonProps {
  variant?: 'text' | 'card' | 'graph-node';
  className?: string;
}

export function Skeleton({ variant = 'card', className = '' }: SkeletonProps) {
  const base = 'animate-pulse bg-light-surface-alt dark:bg-dark-surface-alt';

  if (variant === 'text') {
    return <div className={`h-4 rounded-sm ${base} ${className}`} aria-hidden="true" />;
  }

  if (variant === 'graph-node') {
    return (
      <div
        className={`h-24 w-48 rounded-lg border border-light-border dark:border-dark-border p-3 flex flex-col justify-between ${base} ${className}`}
        aria-hidden="true"
      />
    );
  }

  return (
    <div
      className={`h-32 rounded-lg border border-light-border dark:border-dark-border ${base} ${className}`}
      aria-hidden="true"
    />
  );
}
