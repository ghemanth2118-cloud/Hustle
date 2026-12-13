import { Info, X } from 'lucide-react';
import { useId, useState } from 'react';

export interface TooltipProps {
  label: string;
  content: string;
  variant?: 'standard' | 'dismissible';
}

export function Tooltip({ label, content, variant = 'standard' }: TooltipProps) {
  const [open, setOpen] = useState(false);
  const tooltipId = useId();

  return (
    <div className="relative inline-flex items-center">
      <button
        type="button"
        aria-label={label}
        aria-expanded={open}
        aria-describedby={open ? tooltipId : undefined}
        onClick={() => setOpen((prev) => !prev)}
        onMouseEnter={() => variant === 'standard' && setOpen(true)}
        onMouseLeave={() => variant === 'standard' && setOpen(false)}
        className="w-6 h-6 rounded-full border border-light-border dark:border-dark-border inline-flex items-center justify-center text-light-on-surface-muted dark:text-dark-on-surface-muted hover:text-light-on-surface dark:hover:text-dark-on-surface hover:border-accent-indigo transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo cursor-pointer"
      >
        <Info className="w-3.5 h-3.5" aria-hidden="true" />
      </button>

      {open && (
        <div
          id={tooltipId}
          role="tooltip"
          className="absolute left-1/2 -translate-x-1/2 top-8 z-30 w-64 px-3 py-2 rounded-md bg-dark-surface-alt text-dark-on-surface border border-dark-border text-[13px] leading-[18px] shadow-lg flex items-start gap-2"
        >
          <span className="flex-1">{content}</span>
          {variant === 'dismissible' && (
            <button
              type="button"
              aria-label="Dismiss tip"
              onClick={() => setOpen(false)}
              className="text-dark-on-surface-muted hover:text-dark-on-surface shrink-0 cursor-pointer"
            >
              <X className="w-3.5 h-3.5" aria-hidden="true" />
            </button>
          )}
        </div>
      )}
    </div>
  );
}
