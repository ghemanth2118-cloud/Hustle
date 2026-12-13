const CIRCUMFERENCE = 326.7; // 2 * Math.PI * 52

export interface ProgressRingProps {
  value: number; // 0 to 100
  variant?: 'default' | 'mini';
  label?: string;
  colorClass?: string;
}

export function ProgressRing({
  value,
  variant = 'default',
  label,
  colorClass = 'stroke-accent-indigo',
}: ProgressRingProps) {
  const clamped = Math.max(0, Math.min(100, value));
  const offset = CIRCUMFERENCE - (clamped / 100) * CIRCUMFERENCE;
  const sizeClass = variant === 'mini' ? 'w-16 h-16' : 'w-32 h-32';
  const textClass =
    variant === 'mini'
      ? 'text-[14px] leading-5 font-semibold'
      : 'font-headline text-[28px] leading-9 font-semibold';

  return (
    <div
      className={`relative ${sizeClass} shrink-0 flex items-center justify-center`}
      role="img"
      aria-label={label ?? `${Math.round(clamped)}%`}
    >
      <svg className={`${sizeClass} -rotate-90`} viewBox="0 0 120 120" aria-hidden="true">
        <circle
          cx="60"
          cy="60"
          r="52"
          fill="none"
          stroke="currentColor"
          strokeWidth={variant === 'mini' ? 12 : 10}
          className="text-light-surface-alt dark:text-dark-surface-alt"
        />
        <circle
          cx="60"
          cy="60"
          r="52"
          fill="none"
          strokeWidth={variant === 'mini' ? 12 : 10}
          strokeLinecap="round"
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={offset}
          className={`${colorClass} transition-all duration-surface-enter`}
        />
      </svg>
      <span className={`absolute tabular-nums ${textClass}`}>{Math.round(clamped)}%</span>
    </div>
  );
}
