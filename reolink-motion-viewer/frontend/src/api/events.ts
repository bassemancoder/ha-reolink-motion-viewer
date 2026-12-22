import { API_EVENTS, EXPORT_PAGE_SIZE, PAGE_SIZE, QP } from "../constants";
import type { EventPage, Filters } from "../types";
import { resolveRange } from "../utils/range";
import { buildQuery, getJson } from "./client";

export function fetchEvents(
  filters: Filters,
  page: number,
  force = false,
  pageSize = PAGE_SIZE,
): Promise<EventPage> {
  const { from, to } = resolveRange(filters);
  const query = buildQuery({
    [QP.range]: filters.preset,
    [QP.from]: from || undefined,
    [QP.to]: to || undefined,
    [QP.cameras]: filters.cameras.length ? filters.cameras.join(",") : undefined,
    [QP.types]: filters.types.length ? filters.types.join(",") : undefined,
    [QP.page]: String(page),
    [QP.pageSize]: String(pageSize),
    [QP.fresh]: force ? "1" : undefined,
  });
  return getJson<EventPage>(`${API_EVENTS}${query}`);
}

export async function fetchAllEvents(filters: Filters): Promise<EventPage["events"]> {
  const events: EventPage["events"] = [];
  let page = 1;
  let hasMore = true;
  while (hasMore) {
    const result = await fetchEvents(filters, page, false, EXPORT_PAGE_SIZE);
    events.push(...result.events);
    hasMore = result.has_more;
    page += 1;
  }
  return events;
}
