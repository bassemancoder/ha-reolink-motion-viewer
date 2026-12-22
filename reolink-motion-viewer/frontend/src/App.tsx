import { useEffect, useMemo, useState } from "react";

import CssBaseline from "@mui/material/CssBaseline";
import { ThemeProvider } from "@mui/material/styles";
import useMediaQuery from "@mui/material/useMediaQuery";

import { EventsPage } from "./components/EventsPage";
import { SystemStatusPage } from "./components/SystemStatusPage";
import { STATUS_PAGE_HASH } from "./constants";
import { useHealth } from "./hooks/useHealth";
import { makeTheme } from "./theme";

function isStatusPage(): boolean {
  return window.location.hash === STATUS_PAGE_HASH;
}

export default function App() {
  const prefersDark = useMediaQuery("(prefers-color-scheme: dark)");
  const theme = useMemo(() => makeTheme(prefersDark ? "dark" : "light"), [prefersDark]);

  const [showStatus, setShowStatus] = useState(isStatusPage);
  const [healthRefreshKey, setHealthRefreshKey] = useState(0);
  const health = useHealth(healthRefreshKey);

  useEffect(() => {
    const onHashChange = () => setShowStatus(isStatusPage());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  const openStatus = () => {
    window.location.hash = STATUS_PAGE_HASH;
  };

  const openEvents = () => {
    window.location.hash = "";
  };

  const refreshHealth = () => {
    setHealthRefreshKey((key) => key + 1);
  };

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      {showStatus ? (
        <SystemStatusPage
          health={health}
          onBack={openEvents}
          onRefresh={refreshHealth}
        />
      ) : (
        <EventsPage health={health} onOpenStatus={openStatus} />
      )}
    </ThemeProvider>
  );
}
