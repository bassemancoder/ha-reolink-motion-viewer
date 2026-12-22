import { useEffect, useState } from "react";

import AppBar from "@mui/material/AppBar";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Container from "@mui/material/Container";
import IconButton from "@mui/material/IconButton";
import LinearProgress from "@mui/material/LinearProgress";
import Snackbar from "@mui/material/Snackbar";
import Stack from "@mui/material/Stack";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import DownloadOutlinedIcon from "@mui/icons-material/DownloadOutlined";
import MonitorHeartOutlinedIcon from "@mui/icons-material/MonitorHeartOutlined";
import RefreshIcon from "@mui/icons-material/Refresh";
import VideocamIcon from "@mui/icons-material/Videocam";

import { fetchAllEvents } from "../api/events";
import { TEXT } from "../constants";
import { useCameras } from "../hooks/useCameras";
import { useEvents } from "../hooks/useEvents";
import { useInfiniteScroll } from "../hooks/useInfiniteScroll";
import type { EventItem, Filters, Health } from "../types";
import { defaultFilters, loadFilters, saveFilters } from "../utils/filterStorage";
import { downloadEventsCsv } from "../utils/eventExport";
import { EventGrid } from "./EventGrid";
import { FilterBar } from "./FilterBar";
import { VideoDialog } from "./VideoDialog";

interface Props {
  health: Health | null;
  onOpenStatus: () => void;
}

export function EventsPage({ health, onOpenStatus }: Props) {
  const [filters, setFilters] = useState<Filters>(loadFilters);
  const [selected, setSelected] = useState<EventItem | null>(null);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  const { cameras, error: cameraError } = useCameras();
  const {
    events,
    availableTypes,
    total,
    hasMore,
    loading,
    revalidating,
    error,
    loadMore,
    refresh,
  } = useEvents(filters);
  const loadMoreRef = useInfiniteScroll(
    hasMore && !loading && !revalidating && !error,
    loadMore,
  );

  useEffect(() => saveFilters(filters), [filters]);

  useEffect(() => {
    if (cameras.length === 0 || cameraError) return;
    const available = new Set(cameras.map((camera) => camera.channel));
    setFilters((current) => {
      const validCameras = current.cameras.filter((channel) => available.has(channel));
      return validCameras.length === current.cameras.length
        ? current
        : { ...current, cameras: validCameras };
    });
  }, [cameras, cameraError]);

  const patchFilters = (patch: Partial<Filters>) =>
    setFilters((previous) => ({ ...previous, ...patch }));

  const selectedIndex = selected ? events.findIndex((event) => event.id === selected.id) : -1;
  const step = (delta: number) => {
    const next = events[selectedIndex + delta];
    if (next) {
      setSelected(next);
    }
  };

  const exportEvents = async () => {
    setExporting(true);
    setExportError(null);
    try {
      downloadEventsCsv(await fetchAllEvents(filters));
    } catch (exportFailure) {
      setExportError((exportFailure as Error).message);
    } finally {
      setExporting(false);
    }
  };

  return (
    <>
      <AppBar position="sticky" color="default" elevation={0} variant="outlined">
        <Toolbar variant="dense">
          <VideocamIcon sx={{ mr: 1 }} color="primary" />
          <Typography variant="h6" noWrap sx={{ flexGrow: 1, minWidth: 0 }}>
            {TEXT.appTitle}
            {health?.version && (
              <Typography
                component="span"
                variant="caption"
                color="text.secondary"
                sx={{ ml: 1 }}
              >
                {TEXT.version(health.version)}
              </Typography>
            )}
          </Typography>
          <Typography
            variant="body2"
            color="text.secondary"
            sx={{ display: { xs: "none", sm: "block" }, whiteSpace: "nowrap" }}
          >
            {revalidating ? TEXT.checkingForNew : TEXT.eventsCount(total)}
          </Typography>
          <IconButton
            onClick={() => void exportEvents()}
            disabled={exporting || total === 0}
            aria-label={TEXT.exportEvents}
            title={TEXT.exportEvents}
            sx={{ ml: 1 }}
          >
            {exporting ? <CircularProgress size={20} /> : <DownloadOutlinedIcon />}
          </IconButton>
          <IconButton
            onClick={onOpenStatus}
            aria-label={TEXT.systemStatus}
            title={TEXT.systemStatus}
          >
            <MonitorHeartOutlinedIcon />
          </IconButton>
          <IconButton
            onClick={refresh}
            disabled={loading || revalidating}
            aria-label={TEXT.refresh}
            title={TEXT.refresh}
          >
            <RefreshIcon />
          </IconButton>
        </Toolbar>
        <Box sx={{ height: 3 }}>{(loading || revalidating) && <LinearProgress />}</Box>
      </AppBar>

      <Container maxWidth="xl" sx={{ py: 2 }}>
        <FilterBar
          cameras={cameras}
          availableTypes={availableTypes}
          filters={filters}
          onChange={patchFilters}
          onClear={() => setFilters(defaultFilters([]))}
        />

        <Box
          sx={{
            opacity: loading ? 0.5 : 1,
            pointerEvents: loading ? "none" : "auto",
            transition: "opacity 0.2s ease",
          }}
        >
          {events.length > 0 && <EventGrid events={events} onPlay={setSelected} />}
        </Box>

        {loading && events.length === 0 && (
          <Box sx={{ textAlign: "center", py: 8 }}>
            <CircularProgress />
          </Box>
        )}

        {!loading && !error && events.length === 0 && (
          <Box sx={{ textAlign: "center", py: 8 }}>
            <Typography color="text.secondary">{TEXT.noEvents}</Typography>
          </Box>
        )}

        {!loading && error && events.length === 0 && (
          <Stack alignItems="center" sx={{ py: 8 }} spacing={2}>
            <Typography color="text.secondary">{TEXT.eventsUnavailable}</Typography>
            <Button variant="outlined" onClick={refresh}>
              {TEXT.retry}
            </Button>
          </Stack>
        )}

        <Stack alignItems="center" sx={{ py: 3 }} spacing={2}>
          <Box ref={loadMoreRef} sx={{ width: 1, height: 1 }} aria-hidden="true" />
          {loading && events.length > 0 && <CircularProgress size={28} />}
          {!loading && hasMore && (
            <Button variant="outlined" onClick={loadMore}>
              {TEXT.loadMore}
            </Button>
          )}
        </Stack>
      </Container>

      <VideoDialog
        event={selected}
        hasPrevious={selectedIndex > 0}
        hasNext={selectedIndex >= 0 && selectedIndex < events.length - 1}
        onPrevious={() => step(-1)}
        onNext={() => step(1)}
        onClose={() => setSelected(null)}
      />
      <Snackbar
        open={exportError !== null}
        autoHideDuration={6000}
        onClose={() => setExportError(null)}
      >
        <Alert severity="error" onClose={() => setExportError(null)}>
          {exportError}
        </Alert>
      </Snackbar>
    </>
  );
}