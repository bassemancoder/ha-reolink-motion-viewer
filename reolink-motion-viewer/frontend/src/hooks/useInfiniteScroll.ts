import { useEffect, useRef } from "react";

import { INFINITE_SCROLL_ROOT_MARGIN } from "../constants";

export function useInfiniteScroll(enabled: boolean, onLoad: () => void) {
  const sentinelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const sentinel = sentinelRef.current;
    if (!enabled || !sentinel || !("IntersectionObserver" in window)) {
      return;
    }
    let active = true;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (active && entry.isIntersecting) {
          active = false;
          observer.disconnect();
          onLoad();
        }
      },
      { rootMargin: INFINITE_SCROLL_ROOT_MARGIN },
    );
    observer.observe(sentinel);
    return () => {
      active = false;
      observer.disconnect();
    };
  }, [enabled, onLoad]);

  return sentinelRef;
}