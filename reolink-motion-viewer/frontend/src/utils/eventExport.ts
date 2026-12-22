import {
  CSV_COLUMNS,
  CSV_FILE_PREFIX,
  CSV_MIME_TYPE,
  DOWNLOAD_URL_REVOKE_DELAY_MS,
} from "../constants";
import type { EventItem } from "../types";
import { eventDuration } from "./datetime";
import { typeLabel } from "./labels";

function csvCell(value: string): string {
  return `"${value.replaceAll('"', '""')}"`;
}

export function downloadEventsCsv(events: EventItem[]): void {
  const rows = events.map((event) =>
    [
      event.camera,
      event.start,
      event.end,
      eventDuration(event.start, event.end) ?? "",
      event.types.map(typeLabel).join("; "),
    ]
      .map(csvCell)
      .join(","),
  );
  const blob = new Blob([[CSV_COLUMNS.map(csvCell).join(","), ...rows].join("\r\n")], {
    type: CSV_MIME_TYPE,
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${CSV_FILE_PREFIX}-${new Date().toISOString().slice(0, 10)}.csv`;
  link.hidden = true;
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), DOWNLOAD_URL_REVOKE_DELAY_MS);
}