import { API_CAMERAS } from "../constants";
import type { Camera } from "../types";
import { getJson } from "./client";

export function fetchCameras(): Promise<Camera[]> {
  return getJson<Camera[]>(API_CAMERAS);
}
