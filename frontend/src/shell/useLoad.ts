import { useCallback, useEffect, useState } from "react";

export type Load<T> = { data: T | undefined; error: string | null; loading: boolean; reload: () => void };

/**
 * Abortable read of local evidence keyed by `key`. Loading is derived (the stored result belongs to
 * an older key), so no state is set synchronously inside the effect. The previous data stays
 * available while a new key loads; callers show `loading` beside it rather than a blank page.
 */
export function useLoad<T>(key: string | null, fn: (signal: AbortSignal) => Promise<T>): Load<T> {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<{ key: string | null; data?: T; error: string | null }>({ key: null, error: null });
  const full = key === null ? null : `${key}#${attempt}`;
  useEffect(() => {
    if (full === null) return;
    const controller = new AbortController();
    fn(controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setState({ key: full, data, error: null });
      })
      .catch((e: unknown) => {
        if (!controller.signal.aborted) setState((s) => ({ key: full, data: s.data, error: e instanceof Error ? e.message : String(e) }));
      });
    return () => controller.abort();
    // `fn` is intentionally excluded: the caller's key fully identifies the request.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [full]);
  const reload = useCallback(() => setAttempt((a) => a + 1), []);
  return { data: state.data, error: state.key === full ? state.error : null, loading: full !== null && state.key !== full, reload };
}
