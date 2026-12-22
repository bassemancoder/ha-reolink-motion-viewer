import {
  API_MAINTENANCE_RESCAN,
  API_MAINTENANCE_THUMBNAILS,
} from "../constants";
import type { RescanResult, ThumbnailClearResult } from "../types";
import { postJson } from "./client";

export function clearThumbnailCache(): Promise<ThumbnailClearResult> {
  return postJson<ThumbnailClearResult>(API_MAINTENANCE_THUMBNAILS);
}

export function runFullRescan(): Promise<RescanResult> {
  return postJson<RescanResult>(API_MAINTENANCE_RESCAN);
}