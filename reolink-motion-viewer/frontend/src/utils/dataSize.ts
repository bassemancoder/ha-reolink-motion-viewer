import { BYTES_PER_SIZE_UNIT, DATA_SIZE_UNITS } from "../constants";

export function formatDataSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) {
    return `0 ${DATA_SIZE_UNITS[0]}`;
  }
  let value = bytes;
  let unit = 0;
  while (value >= BYTES_PER_SIZE_UNIT && unit < DATA_SIZE_UNITS.length - 1) {
    value /= BYTES_PER_SIZE_UNIT;
    unit += 1;
  }
  const precision = unit === 0 || value >= 10 ? 0 : 1;
  return `${value.toFixed(precision)} ${DATA_SIZE_UNITS[unit]}`;
}