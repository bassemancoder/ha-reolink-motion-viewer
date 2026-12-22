import { useCallback, useEffect, useRef, useState } from "react";

import { fetchCameras } from "../api/cameras";
import { CAMERA_POLL_MS } from "../constants";
import type { Camera } from "../types";

export function useCameras() {
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const activeRef = useRef(true);
  const inFlightRef = useRef<Promise<void> | null>(null);

  const reload = useCallback(() => {
    if (inFlightRef.current) {
      return inFlightRef.current;
    }
    setLoading(true);
    setError(null);
    const request = fetchCameras()
      .then((result) => {
        if (activeRef.current) {
          setCameras(result);
        }
      })
      .catch((err: Error) => {
        if (activeRef.current) {
          setError(err.message);
        }
      })
      .finally(() => {
        inFlightRef.current = null;
        if (activeRef.current) {
          setLoading(false);
        }
      });
    inFlightRef.current = request;
    return request;
  }, []);

  useEffect(() => {
    activeRef.current = true;
    let cancelled = false;
    let timer: number | undefined;
    const poll = async () => {
      await reload();
      if (!cancelled) {
        timer = window.setTimeout(poll, CAMERA_POLL_MS);
      }
    };
    void poll();
    return () => {
      cancelled = true;
      activeRef.current = false;
      if (timer !== undefined) {
        window.clearTimeout(timer);
      }
    };
  }, [reload]);

  return { cameras, loading, error, reload };
}
