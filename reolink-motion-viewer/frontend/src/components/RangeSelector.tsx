import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";

import { CUSTOM_PRESET, RANGE_PRESETS, TEXT } from "../constants";
import type { Filters, RangePreset } from "../types";

interface Props {
  filters: Filters;
  onChange: (patch: Partial<Filters>) => void;
}

export function RangeSelector({ filters, onChange }: Props) {
  const handlePreset = (_event: React.MouseEvent<HTMLElement>, value: RangePreset | null) => {
    if (value) {
      onChange({ preset: value });
    }
  };

  return (
    <Stack direction="row" spacing={1.5} alignItems="center" flexWrap="wrap" useFlexGap>
      <ToggleButtonGroup
        exclusive
        size="small"
        color="primary"
        value={filters.preset}
        onChange={handlePreset}
        aria-label={TEXT.rangeLabel}
      >
        {RANGE_PRESETS.map((preset) => (
          <ToggleButton key={preset.value} value={preset.value}>
            {preset.label}
          </ToggleButton>
        ))}
        <ToggleButton value={CUSTOM_PRESET}>{TEXT.custom}</ToggleButton>
      </ToggleButtonGroup>

      {filters.preset === CUSTOM_PRESET && (
        <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5} sx={{ width: "100%" }}>
          <TextField
            label={TEXT.fromLabel}
            type="date"
            size="small"
            fullWidth
            value={filters.from}
            onChange={(event) => onChange({ from: event.target.value })}
            InputLabelProps={{ shrink: true }}
          />
          <TextField
            label={TEXT.toLabel}
            type="date"
            size="small"
            fullWidth
            value={filters.to}
            onChange={(event) => onChange({ to: event.target.value })}
            InputLabelProps={{ shrink: true }}
          />
        </Stack>
      )}
    </Stack>
  );
}
