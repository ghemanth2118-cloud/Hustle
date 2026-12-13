import { createContext, useContext } from 'react';

export type ToastVariant = 'success' | 'error';

export interface ToastInput {
  message: string;
  variant?: ToastVariant;
}

export interface ToastContextValue {
  showToast: (input: ToastInput) => void;
}

export const ToastContext = createContext<ToastContextValue | null>(null);

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error('useToast must be used within ToastProvider');
  }
  return ctx;
}
