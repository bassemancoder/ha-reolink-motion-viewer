import { useEffect, useState } from "react";

import { fetchHealth } from "../api/health";
import { HEALTH_POLL_MS, HEALTH_STARTING_POLL_MS } from "../constants";
import type { Health } from "../types";

export function useHealth(refreshKey = 0) {
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    let active = true;
    let timer: number | undefined;
    const poll = async () => {
      let delay = HEALTH_POLL_MS;
      try {
        const result = await fetchHealth();
        delay = result.status === "starting" ? HEALTH_STARTING_POLL_MS : HEALTH_POLL_MS;
        if (active) {
          setHealth(result);
        }
      } catch {
        if (active) {
          setHealth({
            status: "error",
            configured: true,
            nvr_reachable: false,
            detail: null,
          });
        }
      } finally {
        if (active) {
          timer = window.setTimeout(poll, delay);
        }
      }
    };
    void poll();
    return () => {
      active = false;
      if (timer !== undefined) {
        window.clearTimeout(timer);
      }
    };
  }, [refreshKey]);

  return health;
}
