import { AlertTriangle, CheckCircle2, CircleDashed, CircleDot } from 'lucide-react';
import type { MasteryStatus } from '../lib/types';

export interface MasteryBadgeProps {
  status: MasteryStatus;
  mastery?: number;
  showPercent?: boolean;
  compact?: boolean;
  className?: string;
}

const STATUS_META: Record<
  MasteryStatus,
  {
    label: string;
    container: string;
    iconClass: string;
    Icon: typeof CheckCircle2;
  }
> = {
  green: {
    label: 'Mastered',
    container:
      'bg-light-surface dark:bg-mastered/15 border border-mastered/60 text-light-mastered dark:text-mastered',
    iconClass: 'text-mastered',
    Icon: CheckCircle2,
  },
  yellow: {
    label: 'Learning',
    container:
      'bg-light-surface dark:bg-learning/15 border border-learning/60 text-light-learning dark:text-learning',
    iconClass: 'text-learning',
    Icon: CircleDot,
  },
  red: {
    label: 'Weak',
    container:
      'bg-weak/15 border border-weak/50 text-light-weak dark:text-weak',
    iconClass: 'text-weak',
    Icon: AlertTriangle,
  },
  untested: {
    label: 'Not tested',
    container:
      'bg-untested/15 border border-untested/40 text-light-on-surface-muted dark:text-dark-on-surface-muted',
    iconClass: 'text-untested',
    Icon: CircleDashed,
  },
};

export function MasteryBadge({
  status,
  mastery,
  showPercent = true,
  compact = false,
  className = '',
}: MasteryBadgeProps) {
  const meta = STATUS_META[status];
  const Icon = meta.Icon;
  const pct =
    showPercent && status !== 'untested' && mastery != null
      ? `${Math.round(mastery * 100)}%`
      : null;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-medium tabular-nums ${
        compact ? 'px-2 py-0.5 text-[12px] leading-4' : 'px-2.5 py-1 text-[13px] leading-[18px]'
      } ${meta.container} ${className}`}
    >
      <Icon className={`w-3.5 h-3.5 shrink-0 ${meta.iconClass}`} aria-hidden="true" />
      <span>{pct ? `${pct} · ${meta.label}` : meta.label}</span>
    </span>
  );
}
