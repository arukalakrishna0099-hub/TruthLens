import { useCallback, useEffect, useRef, useState } from "react";

/** Run an async function on mount (and when deps change) with loading / error state. */
export function useFetch(fn, deps = []) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const seq = useRef(0);

  const run = useCallback(() => {
    const id = ++seq.current;
    setLoading(true); setError("");
    fn().then((d) => id === seq.current && setData(d))
      .catch((e) => id === seq.current && setError(e.message))
      .finally(() => id === seq.current && setLoading(false));
  }, deps);   // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { run(); }, [run]);
  return { data, error, loading, reload: run };
}

/** Wrap a submit handler with loading / error state. */
export function useAction(fn) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const run = async (...args) => {
    setLoading(true); setError(""); setResult(null);
    try { const r = await fn(...args); setResult(r); return r; }
    catch (e) { setError(e.message); }
    finally { setLoading(false); }
  };
  return { run, loading, error, result, setResult };
}
