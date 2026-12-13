export interface ProgressBarProps {
  value: number; // 0 to 100
  label?: string;
  className?: string;
}

export function ProgressBar({ value, label, className = '' }: ProgressBarProps) {
  const clamped = Math.max(0, Math.min(100, value));

  return (
    <div
      role="progressbar"
      aria-valuenow={Math.round(clamped)}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={label ?? 'Progress'}
      className={`w-full h-1.5 rounded-full bg-light-surface-alt dark:bg-dark-surface-alt overflow-hidden ${className}`}
    >
      <div
        className="h-full bg-accent-indigo rounded-full transition-all duration-surface-enter"
        style={{ width: `${clamped}%` }}
      />
    </div>
  );
}
