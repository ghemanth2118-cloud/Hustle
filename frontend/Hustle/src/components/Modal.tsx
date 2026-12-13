import { X } from 'lucide-react';
import { useEffect } from 'react';
import type { ReactNode } from 'react';
import { Button } from './Button';

export interface ModalProps {
  open: boolean;
  onClose: () => void;
  title: string;
  variant?: 'standard' | 'alert';
  confirmLabel?: string;
  cancelLabel?: string;
  onConfirm?: () => void;
  confirmLoading?: boolean;
  children: ReactNode;
}

export function Modal({
  open,
  onClose,
  title,
  variant = 'standard',
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  onConfirm,
  confirmLoading = false,
  children,
}: ModalProps) {
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/45 backdrop-blur-md"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-title"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md rounded-lg bg-light-surface/95 dark:bg-dark-surface/95 backdrop-blur-md border border-light-border dark:border-dark-border p-6 shadow-xl flex flex-col gap-4 duration-surface-enter"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <h2 id="modal-title" className="font-headline text-[20px] leading-7 font-semibold">
            {title}
          </h2>
          <Button
            variant="icon"
            size="sm"
            aria-label="Close modal"
            onClick={onClose}
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </Button>
        </div>

        <div className="text-[15px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
          {children}
        </div>

        {onConfirm && (
          <div className="flex items-center justify-end gap-2 pt-2 border-t border-light-border dark:border-dark-border">
            <Button variant="ghost" onClick={onClose}>
              {cancelLabel}
            </Button>
            <Button
              variant={variant === 'alert' ? 'destructive' : 'primary'}
              loading={confirmLoading}
              onClick={onConfirm}
            >
              {confirmLabel}
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
