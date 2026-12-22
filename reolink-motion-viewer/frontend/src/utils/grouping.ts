import type { EventItem } from "../types";
import { dayKey, dayLabel } from "./datetime";

export interface DayGroup {
  key: string;
  label: string;
  events: EventItem[];
}

// Groups a newest-first event list into consecutive day buckets.
export function groupEventsByDay(events: EventItem[]): DayGroup[] {
  const groups: DayGroup[] = [];
  let current: DayGroup | null = null;
  for (const event of events) {
    const key = dayKey(event.start);
    if (current === null || current.key !== key) {
      current = { key, label: dayLabel(event.start), events: [] };
      groups.push(current);
    }
    current.events.push(event);
  }
  return groups;
}
