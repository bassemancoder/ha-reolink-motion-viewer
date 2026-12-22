import { useCallback, useEffect, useRef, useState } from "react";

import { fetchEvents } from "../api/events";
import { FIRST_PAGE, REVALIDATE_THROTTLE_MS } from "../constants";
import type { EventItem, Filters, TypeCount } from "../types";

export function useEvents(filters: Filters) {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [availableTypes, setAvailableTypes] = useState<TypeCount[]>([]);
  const [page, setPage] = useState(FIRST_PAGE);
  const [total, setTotal] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(false);
  const [revalidating, setRevalidating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const filtersKey = JSON.stringify(filters);
  const rangeKey = `${filters.preset}|${filters.from}|${filters.to}`;

  // The cached and the revalidating request are in flight together, so responses can
  // arrive out of order. Each request takes a sequence number and only a newer result
  // is ever applied, so a slow cached reply can never overwrite fresher NVR data.
  const seqRef = useRef(0);
  const appliedSeqRef = useRef(0);
  const activeFiltersKeyRef = useRef(filtersKey);
  const pendingRef = useRef(new Map<number, { filtersKey: string; silent: boolean }>());
  activeFiltersKeyRef.current = filtersKey;

  const load = useCallback(
    async (targetPage: number, append: boolean, force = false, silent = false) => {
      const seq = ++seqRef.current;
      const requestFiltersKey = filtersKey;
      pendingRef.current.set(seq, { filtersKey: requestFiltersKey, silent });
      if (silent) {
        setRevalidating(true);
      } else {
        setLoading(true);
      }
      setError(null);
      try {
        const data = await fetchEvents(filters, targetPage, force);
        if (
          requestFiltersKey !== activeFiltersKeyRef.current ||
          seq < appliedSeqRef.current
        ) {
          return;
        }
        appliedSeqRef.current = seq;
        setTotal(data.total);
        setHasMore(data.has_more);
        setPage(data.page);
        setAvailableTypes(data.available_types);
        setEvents((prev) => (append ? [...prev, ...data.events] : data.events));
      } catch (err) {
        if (
          requestFiltersKey !== activeFiltersKeyRef.current ||
          seq < appliedSeqRef.current
        ) {
          return;
        }
        appliedSeqRef.current = seq;
        setError((err as Error).message);
        if (!append) {
          setEvents([]);
        }
      } finally {
        pendingRef.current.delete(seq);
        if (requestFiltersKey === activeFiltersKeyRef.current) {
          const activeRequests = [...pendingRef.current.values()].filter(
            (request) => request.filtersKey === requestFiltersKey,
          );
          setLoading(activeRequests.some((request) => !request.silent));
          setRevalidating(activeRequests.some((request) => request.silent));
        }
      }
    },
    // filters is captured via filtersKey; a new closure is created when it changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [filtersKey],
  );

  const loadRef = useRef(load);
  loadRef.current = load;
  const firstLoadRef = useRef(true);
  const prevRangeRef = useRef(rangeKey);

  // Load whenever the filters change:
  // - first load (panel open): show cached instantly, then silently refresh, so the
  //   panel never blocks on a full NVR rebuild (slow on a Pi with several cameras);
  // - range change: show cached instantly, then silently refresh to current;
  // - camera/type change: cached only (the range's data is already fresh).
  useEffect(() => {
    const first = firstLoadRef.current;
    const rangeChanged = prevRangeRef.current !== rangeKey;
    firstLoadRef.current = false;
    prevRangeRef.current = rangeKey;

    void load(FIRST_PAGE, false);
    if (first || rangeChanged) {
      void load(FIRST_PAGE, false, true, true);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [load]);

  // Silently revalidate against the NVR when the tab is refocused (throttled).
  useEffect(() => {
    let last = Date.now();
    const onVisible = () => {
      if (document.visibilityState !== "visible") return;
      if (Date.now() - last < REVALIDATE_THROTTLE_MS) return;
      last = Date.now();
      void loadRef.current(FIRST_PAGE, false, true, true);
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => document.removeEventListener("visibilitychange", onVisible);
  }, []);

  const loadMore = useCallback(() => {
    if (hasMore && !loading && !revalidating) {
      void load(page + 1, true);
    }
  }, [hasMore, loading, revalidating, page, load]);

  const reload = useCallback(() => {
    void load(FIRST_PAGE, false);
  }, [load]);

  const refresh = useCallback(() => {
    void load(FIRST_PAGE, false, true);
  }, [load]);

  return {
    events,
    availableTypes,
    total,
    hasMore,
    loading,
    revalidating,
    error,
    loadMore,
    reload,
    refresh,
  };
}
