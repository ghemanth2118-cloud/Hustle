import { Loader2 } from 'lucide-react';
import type { ButtonHTMLAttributes, ReactNode } from 'react';

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'destructive' | 'icon';
export type ButtonSize = 'lg' | 'md' | 'sm';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  children?: ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    'bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary hover:bg-light-primary-hover dark:hover:bg-dark-primary-hover active:scale-[0.99]',
  secondary:
    'border border-accent-indigo text-light-on-primary-tint dark:text-dark-on-primary-tint bg-transparent hover:bg-light-primary-tint dark:hover:bg-dark-primary-tint active:scale-[0.99]',
  ghost:
    'bg-transparent text-light-on-surface-muted dark:text-dark-on-surface-muted hover:bg-light-surface-alt dark:hover:bg-dark-surface-alt hover:text-light-on-surface dark:hover:text-dark-on-surface',
  destructive:
    'bg-weak text-dark-on-primary hover:bg-light-weak hover:text-white active:scale-[0.99]',
  icon:
    'border border-light-border dark:border-dark-border bg-light-surface dark:bg-dark-surface text-light-on-surface-muted dark:text-dark-on-surface-muted hover:text-light-on-surface dark:hover:text-dark-on-surface hover:border-accent-indigo rounded-full',
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  lg: 'h-12 px-6 text-[16px] leading-6 font-medium rounded-md',
  md: 'h-10 px-4 text-[14px] leading-5 font-medium rounded-md',
  sm: 'h-8 px-3 text-[13px] leading-[18px] font-medium rounded-md',
};

const ICON_SIZE_CLASSES: Record<ButtonSize, string> = {
  lg: 'h-12 w-12 p-0 rounded-full',
  md: 'h-10 w-10 p-0 rounded-full',
  sm: 'h-8 w-8 p-0 rounded-full',
};

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled,
  className = '',
  type = 'button',
  children,
  ...rest
}: ButtonProps) {
  const sizeClass = variant === 'icon' ? ICON_SIZE_CLASSES[size] : SIZE_CLASSES[size];
  const isDisabled = Boolean(disabled || loading);

  return (
    <button
      type={type}
      disabled={isDisabled}
      aria-busy={loading || undefined}
      className={`relative inline-flex items-center justify-center gap-2 transition-all duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo focus-visible:ring-offset-2 focus-visible:ring-offset-light-background dark:focus-visible:ring-offset-dark-background disabled:opacity-45 disabled:pointer-events-none cursor-pointer ${VARIANT_CLASSES[variant]} ${sizeClass} ${className}`}
      {...rest}
    >
      <span className={`inline-flex items-center justify-center gap-2 ${loading ? 'opacity-0' : ''}`}>
        {children}
      </span>
      {loading && (
        <span className="absolute inset-0 flex items-center justify-center" aria-hidden="true">
          <Loader2 className="w-4 h-4 animate-spin" />
        </span>
      )}
    </button>
  );
}
