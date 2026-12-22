import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import ClearIcon from "@mui/icons-material/Clear";

import { TEXT } from "../constants";
import type { Camera, Filters, TypeCount } from "../types";
import { typeLabel } from "../utils/labels";
import { MultiSelect, type Option } from "./MultiSelect";
import { RangeSelector } from "./RangeSelector";

interface Props {
  cameras: Camera[];
  availableTypes: TypeCount[];
  filters: Filters;
  onChange: (patch: Partial<Filters>) => void;
  onClear: () => void;
}

export function FilterBar({ cameras, availableTypes, filters, onChange, onClear }: Props) {
  const cameraOptions: Option[] = cameras.map((camera) => ({
    value: String(camera.channel),
    label: camera.name,
  }));
  const availableTypeIds = new Set(availableTypes.map((type) => type.id));
  const typeOptions: Option[] = availableTypes.map((type) => ({
    value: type.id,
    label: typeLabel(type.id),
    count: type.count,
  }));
  typeOptions.push(
    ...filters.types
      .filter((type) => !availableTypeIds.has(type))
      .map((type) => ({ value: type, label: typeLabel(type), count: 0 })),
  );

  return (
    <Paper elevation={0} variant="outlined" sx={{ p: 2, mb: 2 }}>
      <Stack spacing={2}>
        <RangeSelector filters={filters} onChange={onChange} />
        <Stack direction={{ xs: "column", md: "row" }} spacing={2} alignItems="stretch">
          <MultiSelect
            label={TEXT.camerasLabel}
            placeholder={TEXT.allCameras}
            options={cameraOptions}
            selected={filters.cameras.map(String)}
            onChange={(values) => onChange({ cameras: values.map(Number) })}
          />
          <MultiSelect
            label={TEXT.typesLabel}
            placeholder={TEXT.allTypes}
            options={typeOptions}
            selected={filters.types}
            onChange={(values) => onChange({ types: values })}
          />
          <Button
            onClick={onClear}
            startIcon={<ClearIcon />}
            color="inherit"
            sx={{ whiteSpace: "nowrap" }}
          >
            {TEXT.clear}
          </Button>
        </Stack>
      </Stack>
    </Paper>
  );
}
