import Checkbox from "@mui/material/Checkbox";
import Chip from "@mui/material/Chip";
import FormControl from "@mui/material/FormControl";
import InputLabel from "@mui/material/InputLabel";
import ListItemText from "@mui/material/ListItemText";
import MenuItem from "@mui/material/MenuItem";
import OutlinedInput from "@mui/material/OutlinedInput";
import Select, { type SelectChangeEvent } from "@mui/material/Select";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

export interface Option {
  value: string;
  label: string;
  count?: number;
}

interface Props {
  label: string;
  placeholder: string;
  options: Option[];
  selected: string[];
  onChange: (values: string[]) => void;
}

export function MultiSelect({ label, placeholder, options, selected, onChange }: Props) {
  const handleChange = (event: SelectChangeEvent<string[]>) => {
    const value = event.target.value;
    onChange(typeof value === "string" ? value.split(",") : value);
  };

  const labelFor = (value: string) =>
    options.find((option) => option.value === value)?.label ?? value;

  return (
    <FormControl sx={{ minWidth: 0, flex: 1 }} size="small">
      <InputLabel shrink>{label}</InputLabel>
      <Select
        multiple
        value={selected}
        onChange={handleChange}
        input={<OutlinedInput notched label={label} />}
        displayEmpty
        renderValue={(values) =>
          values.length === 0 ? (
            <Box component="span" sx={{ opacity: 0.6 }}>
              {placeholder}
            </Box>
          ) : (
            <Box sx={{ display: "flex", flexWrap: "wrap", gap: 0.5 }}>
              {values.map((value) => (
                <Chip key={value} size="small" label={labelFor(value)} />
              ))}
            </Box>
          )
        }
      >
        {options.map((option) => (
          <MenuItem key={option.value} value={option.value}>
            <Checkbox checked={selected.includes(option.value)} />
            <ListItemText primary={option.label} />
            {option.count !== undefined && (
              <Typography variant="caption" color="text.secondary" sx={{ ml: 1 }}>
                {option.count}
              </Typography>
            )}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );
}
