import { TYPE_COLORS, TYPE_LABELS } from "../constants";

// Format a type id into a display label; unknown ids fall back to Title Case so
// new detection types the NVR emits still render sensibly.
export function typeLabel(id: string): string {
  if (TYPE_LABELS[id]) {
    return TYPE_LABELS[id];
  }
  return id
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export function typeColor(id: string) {
  return TYPE_COLORS[id] ?? "default";
}
