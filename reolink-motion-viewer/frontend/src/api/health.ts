import { API_HEALTH } from "../constants";
import type { Health } from "../types";
import { getJson } from "./client";

export function fetchHealth(): Promise<Health> {
  return getJson<Health>(API_HEALTH);
}
