import type { LucideIcon } from 'lucide-react';

export interface TabItem<T extends string> {
  id: T;
  label: string;
  icon?: LucideIcon;
  badge?: string | number;
}

export interface TabsProps<T extends string> {
  items: TabItem<T>[];
  activeId: T;
  onChange: (id: T) => void;
  ariaLabel?: string;
}

export function Tabs<T extends string>({
  items,
  activeId,
  onChange,
  ariaLabel = 'Tabs',
}: TabsProps<T>) {
  return (
    <div
      role="tablist"
      aria-label={ariaLabel}
      className="flex items-center gap-6 border-b border-light-border dark:border-dark-border overflow-x-auto"
    >
      {items.map((item) => {
        const active = item.id === activeId;
        const Icon = item.icon;
        return (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(item.id)}
            className={`relative py-3 inline-flex items-center gap-2 text-[14px] leading-5 font-medium whitespace-nowrap transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo rounded-t-sm cursor-pointer ${
              active
                ? 'text-light-on-primary-tint dark:text-dark-on-primary-tint'
                : 'text-light-on-surface-muted dark:text-dark-on-surface-muted hover:text-light-on-surface dark:hover:text-dark-on-surface'
            }`}
          >
            {Icon && <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />}
            <span>{item.label}</span>
            {item.badge !== undefined && (
              <span className="px-2 py-0.5 rounded-full bg-light-surface-alt dark:bg-dark-surface-alt text-[12px] leading-4 tabular-nums">
                {item.badge}
              </span>
            )}
            {active && (
              <span className="absolute inset-x-0 bottom-0 h-0.5 bg-accent-indigo rounded-full" />
            )}
          </button>
        );
      })}
    </div>
  );
}
