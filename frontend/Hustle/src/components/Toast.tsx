import { AlertTriangle, CheckCircle2, X } from 'lucide-react';
import { useCallback, useState } from 'react';
import type { ReactNode } from 'react';
import { ToastContext } from '../lib/toastContext';
import type { ToastInput, ToastVariant } from '../lib/toastContext';

interface ToastRecord {
  id: number;
  message: string;
  variant: ToastVariant;
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastRecord[]>([]);

  const dismiss = useCallback((id: number) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const showToast = useCallback(
    ({ message, variant = 'success' }: ToastInput) => {
      const id = Date.now() + Math.floor(Math.random() * 1000);
      setToasts((prev) => [...prev, { id, message, variant }]);
      window.setTimeout(() => {
        dismiss(id);
      }, 3600);
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      <div
        aria-live="polite"
        className="fixed z-50 bottom-20 inset-x-4 lg:bottom-6 lg:left-auto lg:right-6 lg:w-96 flex flex-col gap-2 pointer-events-none"
      >
        {toasts.map((toast) => {
          const isError = toast.variant === 'error';
          return (
            <div
              key={toast.id}
              role="status"
              className={`pointer-events-auto flex items-center justify-between gap-3 px-4 py-3 rounded-md border shadow-lg bg-light-surface dark:bg-dark-surface transition-all duration-surface-enter ${
                isError ? 'border-weak/60' : 'border-mastered/60'
              }`}
            >
              <div className="flex items-center gap-2.5 min-w-0">
                {isError ? (
                  <AlertTriangle className="w-4 h-4 text-weak shrink-0" aria-hidden="true" />
                ) : (
                  <CheckCircle2 className="w-4 h-4 text-mastered shrink-0" aria-hidden="true" />
                )}
                <span className="text-[14px] leading-5 text-light-on-surface dark:text-dark-on-surface">
                  {toast.message}
                </span>
              </div>
              <button
                type="button"
                aria-label="Dismiss notification"
                onClick={() => dismiss(toast.id)}
                className="w-7 h-7 rounded-full inline-flex items-center justify-center text-light-on-surface-muted dark:text-dark-on-surface-muted hover:bg-light-surface-alt dark:hover:bg-dark-surface-alt shrink-0 cursor-pointer"
              >
                <X className="w-3.5 h-3.5" aria-hidden="true" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}
