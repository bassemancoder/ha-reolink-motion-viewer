import { useState } from "react";

import Alert from "@mui/material/Alert";
import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import CircularProgress from "@mui/material/CircularProgress";
import Container from "@mui/material/Container";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import Divider from "@mui/material/Divider";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import ArrowBackIcon from "@mui/icons-material/ArrowBack";
import DeleteSweepOutlinedIcon from "@mui/icons-material/DeleteSweepOutlined";
import ManageSearchOutlinedIcon from "@mui/icons-material/ManageSearchOutlined";

import { clearThumbnailCache, runFullRescan } from "../api/maintenance";
import { CHANNEL_STATUS_LABELS, TEXT } from "../constants";
import type { Health } from "../types";
import { formatDataSize } from "../utils/dataSize";
import { formatDateTime } from "../utils/datetime";

interface Props {
  health: Health | null;
  onBack: () => void;
  onRefresh: () => void;
}

interface MetricProps {
  label: string;
  value: string;
}

function Metric({ label, value }: MetricProps) {
  return (
    <Box sx={{ minWidth: 0 }}>
      <Typography variant="caption" color="text.secondary" component="div">
        {label}
      </Typography>
      <Typography variant="body1" sx={{ overflowWrap: "anywhere" }}>
        {value}
      </Typography>
    </Box>
  );
}

function statusLabel(health: Health): string {
  if (!health.configured) return TEXT.statusUnconfigured;
  if (health.status === "starting") return TEXT.statusConnecting;
  return health.nvr_reachable ? TEXT.statusHealthy : TEXT.statusUnavailable;
}

function statusColor(health: Health): "success" | "warning" | "error" | "info" {
  if (!health.configured) return "warning";
  if (health.status === "starting") return "info";
  return health.nvr_reachable ? "success" : "error";
}

function formatRangeKey(key: string): string {
  const [kind, range, stream] = key.split(":");
  return kind === "preset" && range && stream
    ? TEXT.statusRange(range, stream)
    : key;
}

export function SystemStatusPage({ health, onBack, onRefresh }: Props) {
  const operational = health?.operational;
  const [confirmClear, setConfirmClear] = useState(false);
  const [action, setAction] = useState<"clear" | "scan" | null>(null);
  const [notice, setNotice] = useState<{
    severity: "success" | "error";
    message: string;
  } | null>(null);

  const handleRescan = async () => {
    setAction("scan");
    setNotice(null);
    try {
      const result = await runFullRescan();
      setNotice({
        severity: "success",
        message: TEXT.fullScanComplete(
          result.total,
          result.degraded_channels.length,
        ),
      });
      onRefresh();
    } catch (error) {
      setNotice({ severity: "error", message: (error as Error).message });
    } finally {
      setAction(null);
    }
  };

  const handleClear = async () => {
    setConfirmClear(false);
    setAction("clear");
    setNotice(null);
    try {
      const result = await clearThumbnailCache();
      setNotice({
        severity: "success",
        message: TEXT.thumbnailCacheCleared(
          result.removed_items,
          formatDataSize(result.removed_bytes),
        ),
      });
      onRefresh();
    } catch (error) {
      setNotice({ severity: "error", message: (error as Error).message });
    } finally {
      setAction(null);
    }
  };

  return (
    <>
      <AppBar position="sticky" color="default" elevation={0} variant="outlined">
        <Toolbar variant="dense">
          <IconButton onClick={onBack} aria-label={TEXT.backToEvents} title={TEXT.backToEvents}>
            <ArrowBackIcon />
          </IconButton>
          <Typography variant="h6" noWrap sx={{ flexGrow: 1, ml: 1 }}>
            {TEXT.systemStatus}
          </Typography>
          {health?.version && (
            <Typography variant="caption" color="text.secondary">
              {TEXT.version(health.version)}
            </Typography>
          )}
        </Toolbar>
      </AppBar>

      <Container maxWidth="md" sx={{ py: { xs: 2, sm: 3 } }}>
        {!health ? (
          <Box sx={{ display: "grid", placeItems: "center", py: 10 }}>
            <CircularProgress aria-label={TEXT.loadingStatus} />
          </Box>
        ) : (
          <Stack divider={<Divider flexItem />} spacing={0}>
            <Box component="section" sx={{ pb: 3 }}>
              <Stack direction="row" alignItems="center" justifyContent="space-between" spacing={2}>
                <Box>
                  <Typography variant="overline" color="text.secondary">
                    {TEXT.overallStatus}
                  </Typography>
                  <Typography variant="h5">{TEXT.systemStatus}</Typography>
                </Box>
                <Chip label={statusLabel(health)} color={statusColor(health)} />
              </Stack>
              {health.detail && (
                <Alert severity={health.configured ? "error" : "warning"} sx={{ mt: 2 }}>
                  {health.detail}
                </Alert>
              )}
              {notice && (
                <Alert severity={notice.severity} sx={{ mt: 2 }} onClose={() => setNotice(null)}>
                  {notice.message}
                </Alert>
              )}
            </Box>

            <Box component="section" sx={{ py: 3 }}>
              <Stack
                direction={{ xs: "column", sm: "row" }}
                alignItems={{ xs: "stretch", sm: "center" }}
                justifyContent="space-between"
                spacing={1.5}
                sx={{ mb: 2 }}
              >
                <Typography variant="h6">{TEXT.eventScanning}</Typography>
                <Button
                  variant="outlined"
                  startIcon={
                    action === "scan" ? (
                      <CircularProgress size={18} />
                    ) : (
                      <ManageSearchOutlinedIcon />
                    )
                  }
                  onClick={() => void handleRescan()}
                  disabled={!health.configured || action !== null || operational?.scan_active}
                >
                  {action === "scan" ? TEXT.fullScanRunning : TEXT.runFullScan}
                </Button>
              </Stack>
              <Box
                sx={{
                  display: "grid",
                  gridTemplateColumns: { xs: "1fr 1fr", sm: "repeat(3, 1fr)" },
                  gap: 2,
                }}
              >
                <Metric
                  label={TEXT.scanState}
                  value={operational?.scan_active ? TEXT.scanRunning : TEXT.scanIdle}
                />
                <Metric label={TEXT.scanMode} value={operational?.last_scan_mode ?? TEXT.notAvailable} />
                <Metric
                  label={TEXT.scanDuration}
                  value={
                    operational?.last_scan_duration_ms === null ||
                    operational?.last_scan_duration_ms === undefined
                      ? TEXT.notAvailable
                      : TEXT.milliseconds(operational.last_scan_duration_ms)
                  }
                />
                <Metric
                  label={TEXT.lastCompletedScan}
                  value={
                    operational?.last_scan_completed
                      ? formatDateTime(operational.last_scan_completed)
                      : TEXT.notAvailable
                  }
                />
                <Metric
                  label={TEXT.lastCompleteScan}
                  value={
                    operational?.last_successful_scan
                      ? formatDateTime(operational.last_successful_scan)
                      : TEXT.notAvailable
                  }
                />
                <Metric
                  label={TEXT.backgroundError}
                  value={operational?.background_error ?? TEXT.none}
                />
                <Metric
                  label={TEXT.backgroundEventRefresh}
                  value={
                    operational?.background_event_refresh ? TEXT.enabled : TEXT.disabled
                  }
                />
                <Metric
                  label={TEXT.backgroundThumbnailPrefetch}
                  value={
                    operational?.background_thumbnail_prefetch ? TEXT.enabled : TEXT.disabled
                  }
                />
              </Box>

              <Typography variant="subtitle2" sx={{ mt: 3, mb: 1 }}>
                {TEXT.cameraResults}
              </Typography>
              {operational?.channels.length ? (
                <Stack divider={<Divider flexItem />}>
                  {operational.channels.map((channel) => (
                    <Box
                      key={channel.channel}
                      sx={{
                        display: "grid",
                        gridTemplateColumns: { xs: "1fr auto", sm: "1fr auto auto" },
                        gap: 2,
                        alignItems: "center",
                        py: 1.25,
                      }}
                    >
                      <Box>
                        <Typography>
                          {channel.camera || TEXT.channel(channel.channel)}
                        </Typography>
                        <Typography
                          variant="caption"
                          color="text.secondary"
                          sx={{ display: { xs: "block", sm: "none" } }}
                        >
                          {TEXT.channelResult(channel.event_count, channel.duration_ms)}
                        </Typography>
                        <Typography variant="caption" color="text.secondary" component="div">
                          {TEXT.lastSuccessfulScan}: {channel.last_successful_scan
                            ? formatDateTime(channel.last_successful_scan)
                            : TEXT.notAvailable}
                        </Typography>
                        <Typography variant="caption" color="text.secondary" component="div">
                          {TEXT.latestKnownEvent}: {channel.latest_event_time
                            ? formatDateTime(channel.latest_event_time)
                            : TEXT.notAvailable}
                        </Typography>
                      </Box>
                      <Chip
                        size="small"
                        label={CHANNEL_STATUS_LABELS[channel.status] ?? channel.status}
                        color={channel.status === "ok" ? "success" : "warning"}
                      />
                      <Typography
                        variant="body2"
                        color="text.secondary"
                        sx={{ display: { xs: "none", sm: "block" }, minWidth: 130 }}
                      >
                        {TEXT.channelResult(channel.event_count, channel.duration_ms)}
                      </Typography>
                    </Box>
                  ))}
                </Stack>
              ) : (
                <Typography color="text.secondary">{TEXT.noScanResults}</Typography>
              )}
            </Box>

            <Box component="section" sx={{ py: 3 }}>
              <Typography variant="h6" sx={{ mb: 2 }}>
                {TEXT.eventCache}
              </Typography>
              {operational?.cache.length ? (
                <Stack divider={<Divider flexItem />}>
                  {operational.cache.map((entry) => (
                    <Box
                      key={entry.range_key}
                      sx={{
                        display: "grid",
                        gridTemplateColumns: { xs: "1fr auto", sm: "1fr auto auto" },
                        gap: 2,
                        alignItems: "center",
                        py: 1.25,
                      }}
                    >
                      <Box>
                        <Typography>{formatRangeKey(entry.range_key)}</Typography>
                        <Typography
                          variant="caption"
                          color="text.secondary"
                          sx={{ display: { xs: "block", sm: "none" } }}
                        >
                          {TEXT.secondsOld(entry.age_seconds)}
                        </Typography>
                        {entry.degraded_channels.length > 0 && (
                          <Typography variant="caption" color="warning.main">
                            {TEXT.degradedChannelCount(entry.degraded_channels.length)}
                          </Typography>
                        )}
                      </Box>
                      <Typography variant="body2">{TEXT.eventTotal(entry.event_count)}</Typography>
                      <Typography
                        variant="body2"
                        color="text.secondary"
                        sx={{ display: { xs: "none", sm: "block" }, minWidth: 90 }}
                      >
                        {TEXT.secondsOld(entry.age_seconds)}
                      </Typography>
                    </Box>
                  ))}
                </Stack>
              ) : (
                <Typography color="text.secondary">{TEXT.noCachedRanges}</Typography>
              )}
            </Box>

            <Box component="section" sx={{ pt: 3 }}>
              <Typography variant="h6" sx={{ mb: 2 }}>
                {TEXT.mediaProcessing}
              </Typography>
              <Box
                sx={{
                  display: "grid",
                  gridTemplateColumns: { xs: "repeat(2, 1fr)", sm: "repeat(4, 1fr)" },
                  gap: 2,
                }}
              >
                <Metric label={TEXT.activeJobs} value={String(operational?.ffmpeg.active ?? 0)} />
                <Metric label={TEXT.queuedJobs} value={String(operational?.ffmpeg.queued ?? 0)} />
                <Metric label={TEXT.processLimit} value={String(operational?.ffmpeg.limit ?? 0)} />
                <Metric
                  label={TEXT.generatedThumbnails}
                  value={String(operational?.thumbnails.item_count ?? 0)}
                />
                <Metric
                  label={TEXT.thumbnailDataSize}
                  value={formatDataSize(operational?.thumbnails.total_bytes ?? 0)}
                />
                <Metric
                  label={TEXT.thumbnailItemLimit}
                  value={String(operational?.thumbnails.max_items ?? 0)}
                />
                <Metric
                  label={TEXT.thumbnailDataLimit}
                  value={formatDataSize(operational?.thumbnails.max_bytes ?? 0)}
                />
              </Box>
              <Button
                color="error"
                variant="outlined"
                startIcon={
                  action === "clear" ? (
                    <CircularProgress size={18} />
                  ) : (
                    <DeleteSweepOutlinedIcon />
                  )
                }
                onClick={() => setConfirmClear(true)}
                disabled={action !== null || (operational?.thumbnails.item_count ?? 0) === 0}
                sx={{ mt: 3 }}
              >
                {action === "clear" ? TEXT.clearingThumbnailCache : TEXT.clearThumbnailCache}
              </Button>
            </Box>
          </Stack>
        )}
      </Container>

      <Dialog open={confirmClear} onClose={() => setConfirmClear(false)}>
        <DialogTitle>{TEXT.clearThumbnailCache}</DialogTitle>
        <DialogContent>
          <Typography>{TEXT.clearThumbnailCacheConfirm}</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmClear(false)}>{TEXT.cancel}</Button>
          <Button color="error" variant="contained" onClick={() => void handleClear()}>
            {TEXT.clear}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}