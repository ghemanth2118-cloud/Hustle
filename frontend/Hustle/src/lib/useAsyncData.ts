import { useCallback, useEffect, useState } from 'react';
import { ApiError } from './api';

export interface AsyncState<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
}

export function useAsyncData<T>(fetcher: () => Promise<T>, fallbackError = 'Request failed.') {
  const [reloadKey, setReloadKey] = useState(0);
  const [state, setState] = useState<AsyncState<T>>({
    data: null,
    loading: true,
    error: null,
  });

  const retry = useCallback(() => {
    setState((prev) => ({ ...prev, loading: true, error: null }));
    setReloadKey((k) => k + 1);
  }, []);

  const setData = useCallback((updater: T | ((prev: T | null) => T | null)) => {
    setState((prev) => ({
      ...prev,
      data: typeof updater === 'function' ? (updater as (p: T | null) => T | null)(prev.data) : updater,
    }));
  }, []);

  useEffect(() => {
    let cancelled = false;
    fetcher().then(
      (data) => {
        if (!cancelled) {
          setState({ data, loading: false, error: null });
        }
      },
      (err: unknown) => {
        if (!cancelled) {
          const message = err instanceof ApiError ? err.message : fallbackError;
          setState({ data: null, loading: false, error: message });
        }
      }
    );
    return () => {
      cancelled = true;
    };
  }, [fetcher, fallbackError, reloadKey]);

  return {
    data: state.data,
    loading: state.loading,
    error: state.error,
    setData,
    retry,
  };
}
