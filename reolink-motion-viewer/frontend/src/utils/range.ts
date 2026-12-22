import { CUSTOM_PRESET, RANGE_PRESETS } from "../constants";
import type { Filters } from "../types";
import { localIso } from "./datetime";

// Resolves the active filters into concrete from/to values sent to the API.
// Time-based presets are computed relative to "now" at call time; custom uses the
// picked dates directly (the backend treats a date-only `to` as the whole day).
export function resolveRange(filters: Filters): { from: string; to: string } {
  if (filters.preset === CUSTOM_PRESET) {
    return { from: filters.from, to: filters.to };
  }
  const preset = RANGE_PRESETS.find((option) => option.value === filters.preset);
  const hours = preset?.hours ?? 24;
  const now = new Date();
  const from = new Date(now.getTime() - hours * 60 * 60 * 1000);
  return { from: localIso(from), to: localIso(now) };
}
