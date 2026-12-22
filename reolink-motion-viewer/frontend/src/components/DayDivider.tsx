import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import Typography from "@mui/material/Typography";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";

import { DAY_HEADER_TOP } from "../constants";

interface Props {
  label: string;
  count: number;
  collapsed: boolean;
  onToggle: () => void;
}

// Sticky, clickable per-day header. Clicking collapses/expands that day's events.
export function DayDivider({ label, count, collapsed, onToggle }: Props) {
  return (
    <Box
      onClick={onToggle}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onToggle();
        }
      }}
      role="button"
      tabIndex={0}
      aria-expanded={!collapsed}
      sx={{
        position: "sticky",
        top: DAY_HEADER_TOP,
        zIndex: 2,
        bgcolor: "background.default",
        display: "flex",
        alignItems: "center",
        gap: 1,
        py: 1,
        mb: 1,
        cursor: "pointer",
        userSelect: "none",
        borderBottom: 1,
        borderColor: "divider",
        "&:hover": { color: "primary.main" },
        "&:focus-visible": { outline: "2px solid", outlineColor: "primary.main" },
      }}
    >
      <ExpandMoreIcon
        fontSize="small"
        sx={{
          transform: collapsed ? "rotate(-90deg)" : "none",
          transition: "transform 0.2s ease",
        }}
      />
      <Typography variant="subtitle1" fontWeight={600}>
        {label}
      </Typography>
      <Chip size="small" label={count} />
    </Box>
  );
}
