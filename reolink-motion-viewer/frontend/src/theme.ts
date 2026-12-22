import { createTheme, type Theme } from "@mui/material/styles";

// Builds a Home-Assistant-flavoured theme. Mode follows the OS preference so the
// panel matches HA's light/dark setting.
export function makeTheme(mode: "light" | "dark"): Theme {
  return createTheme({
    palette: {
      mode,
      primary: { main: "#03a9f4" },
      background:
        mode === "dark"
          ? { default: "#111418", paper: "#1c1f26" }
          : { default: "#f5f7fa", paper: "#ffffff" },
    },
    shape: { borderRadius: 12 },
    typography: {
      fontFamily:
        "Roboto, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif",
    },
    components: {
      MuiCard: {
        styleOverrides: {
          root: { overflow: "hidden" },
        },
      },
      MuiCardActionArea: {
        styleOverrides: {
          root: {
            "&.Mui-focusVisible": {
              outline: "3px solid currentColor",
              outlineOffset: "-3px",
            },
          },
        },
      },
      MuiIconButton: {
        styleOverrides: {
          root: {
            "&:focus-visible": {
              outline: "3px solid currentColor",
              outlineOffset: "2px",
            },
          },
        },
      },
    },
  });
}
