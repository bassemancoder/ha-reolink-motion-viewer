import {
  CUSTOM_PRESET,
  DEFAULT_PRESET,
  DEFAULT_TYPES,
  FILTER_STORAGE_KEY,
  FILTER_STORAGE_VERSION,
  ISO_DATE_PATTERN,
  RANGE_PRESETS,
} from "../constants";
import type { Filters, RangePreset } from "../types";
import { todayIso } from "./datetime";

interface StoredFilters {
  version: number;
  filters: Filters;
}

const validPresets = new Set<RangePreset>([
  ...RANGE_PRESETS.map((preset) => preset.value),
  CUSTOM_PRESET,
]);

export function defaultFilters(types: string[] = [...DEFAULT_TYPES]): Filters {
  const today = todayIso();
  return {
    preset: DEFAULT_PRESET,
    from: today,
    to: today,
    cameras: [],
    types,
  };
}

function isStringArray(value: unknown): value is string[] {
  return (
    Array.isArray(value) &&
    value.every((item) => typeof item === "string" && item.trim().length > 0)
  );
}

function isNumberArray(value: unknown): value is number[] {
  return (
    Array.isArray(value) &&
    value.every((item) => Number.isInteger(item) && item >= 0)
  );
}

function isIsoDate(value: unknown): value is string {
  if (typeof value !== "string" || !ISO_DATE_PATTERN.test(value)) return false;
  const [year, month, day] = value.split("-").map(Number);
  const parsed = new Date(Date.UTC(year, month - 1, day));
  return (
    parsed.getUTCFullYear() === year &&
    parsed.getUTCMonth() === month - 1 &&
    parsed.getUTCDate() === day
  );
}

export function loadFilters(): Filters {
  try {
    const raw = window.localStorage.getItem(FILTER_STORAGE_KEY);
    if (!raw) return defaultFilters();
    const stored = JSON.parse(raw) as Partial<StoredFilters>;
    const filters = stored.filters as Partial<Filters> | undefined;
    if (
      stored.version !== FILTER_STORAGE_VERSION ||
      !filters ||
      !validPresets.has(filters.preset as RangePreset) ||
      !isNumberArray(filters.cameras) ||
      !isStringArray(filters.types)
    ) {
      return defaultFilters();
    }
    if (filters.preset === CUSTOM_PRESET) {
      if (
        !isIsoDate(filters.from) ||
        !isIsoDate(filters.to) ||
        filters.from > filters.to
      ) {
        return defaultFilters();
      }
      return filters as Filters;
    }
    return {
      ...(filters as Filters),
      from: todayIso(),
      to: todayIso(),
    };
  } catch {
    return defaultFilters();
  }
}

export function saveFilters(filters: Filters): void {
  try {
    const stored: StoredFilters = { version: FILTER_STORAGE_VERSION, filters };
    window.localStorage.setItem(FILTER_STORAGE_KEY, JSON.stringify(stored));
  } catch {
    // Storage can be unavailable in a private or restricted ingress frame.
  }
}