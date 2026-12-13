import type { HTMLAttributes, ReactNode } from 'react';

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'interactive';
  children: ReactNode;
}

export function Card({
  variant = 'default',
  className = '',
  children,
  ...rest
}: CardProps) {
  const interactiveClasses =
    variant === 'interactive'
      ? 'hover:border-accent-indigo transition-colors duration-state-change cursor-pointer focus-within:ring-2 focus-within:ring-accent-indigo'
      : '';

  return (
    <div
      className={`bg-light-surface dark:bg-dark-surface border border-light-border dark:border-dark-border rounded-lg ${interactiveClasses} ${className}`}
      {...rest}
    >
      {children}
    </div>
  );
}
