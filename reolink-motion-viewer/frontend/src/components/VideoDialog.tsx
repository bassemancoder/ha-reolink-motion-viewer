import { useEffect, useRef, useState } from "react";

import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Dialog from "@mui/material/Dialog";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import IconButton from "@mui/material/IconButton";
import MenuItem from "@mui/material/MenuItem";
import Select from "@mui/material/Select";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import CloseIcon from "@mui/icons-material/Close";
import DownloadIcon from "@mui/icons-material/Download";
import Forward10Icon from "@mui/icons-material/Forward10";
import FullscreenIcon from "@mui/icons-material/Fullscreen";
import PauseIcon from "@mui/icons-material/Pause";
import PlayArrowIcon from "@mui/icons-material/PlayArrow";
import Replay10Icon from "@mui/icons-material/Replay10";
import SkipNextIcon from "@mui/icons-material/SkipNext";
import SkipPreviousIcon from "@mui/icons-material/SkipPrevious";
import VolumeOffIcon from "@mui/icons-material/VolumeOff";
import VolumeUpIcon from "@mui/icons-material/VolumeUp";
import { useTheme } from "@mui/material/styles";
import useMediaQuery from "@mui/material/useMediaQuery";

import { DEFAULT_PLAYBACK_SPEED, PLAYBACK_SPEEDS, SKIP_SECONDS, TEXT } from "../constants";
import type { EventItem } from "../types";
import { formatClock, formatDateTime } from "../utils/datetime";
import { typeLabel } from "../utils/labels";

interface Props {
  event: EventItem | null;
  hasPrevious: boolean;
  hasNext: boolean;
  onPrevious: () => void;
  onNext: () => void;
  onClose: () => void;
}

function downloadName(event: EventItem): string {
  return `${event.camera}-${event.start}`.replace(/[^a-z0-9]+/gi, "-") + ".mp4";
}

export function VideoDialog({
  event,
  hasPrevious,
  hasNext,
  onPrevious,
  onNext,
  onClose,
}: Props) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [failed, setFailed] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [position, setPosition] = useState(0);
  const [duration, setDuration] = useState(0);
  const [muted, setMuted] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState(DEFAULT_PLAYBACK_SPEED);

  const theme = useTheme();
  const fullScreen = useMediaQuery(theme.breakpoints.down("sm"));

  const skip = (delta: number) => {
    const video = videoRef.current;
    if (video) {
      video.currentTime = Math.max(0, video.currentTime + delta);
    }
  };

  const togglePlay = () => {
    const video = videoRef.current;
    if (video) {
      void (video.paused ? video.play() : video.pause());
    }
  };

  const toggleMuted = () => {
    const video = videoRef.current;
    if (video) {
      video.muted = !video.muted;
      setMuted(video.muted);
    }
  };

  const changePlaybackSpeed = (speed: number) => {
    const video = videoRef.current;
    if (video) {
      video.playbackRate = speed;
    }
    setPlaybackSpeed(speed);
  };

  // Drop the previous clip's connection immediately when switching or closing;
  // leaving it to unmount alone can hold an NVR playback session open.
  useEffect(() => {
    const video = videoRef.current;
    return () => {
      if (video) {
        video.pause();
        video.removeAttribute("src");
        video.load();
      }
    };
  }, [event?.id]);

  useEffect(() => {
    if (!event) {
      return;
    }
    const onKey = (e: KeyboardEvent) => {
      const video = videoRef.current;
      if (e.key === "ArrowUp") {
        e.preventDefault();
        onPrevious();
        return;
      }
      if (e.key === "ArrowDown") {
        e.preventDefault();
        onNext();
        return;
      }
      if (!video) return;
      if (e.key === "ArrowLeft") {
        e.preventDefault();
        video.currentTime = Math.max(0, video.currentTime - SKIP_SECONDS);
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        video.currentTime = Math.max(0, video.currentTime + SKIP_SECONDS);
      } else if (e.key === " ") {
        e.preventDefault();
        void (video.paused ? video.play() : video.pause());
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [event, onNext, onPrevious]);

  return (
    <Dialog open={event !== null} onClose={onClose} maxWidth="md" fullWidth fullScreen={fullScreen}>
      {event && (
        <>
          <DialogTitle sx={{ pr: 16 }}>
            <Stack spacing={0.5}>
              <Typography variant="h6" component="span">
                {event.camera}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {formatDateTime(event.start)} · {event.types.map(typeLabel).join(", ")}
              </Typography>
            </Stack>
            <Box sx={{ position: "absolute", right: 8, top: 8, display: "flex", gap: 0.5 }}>
              <IconButton
                component="a"
                href={event.video_url}
                download={downloadName(event)}
                aria-label={TEXT.download}
                title={TEXT.download}
              >
                <DownloadIcon />
              </IconButton>
              <IconButton
                onClick={() => videoRef.current?.requestFullscreen()}
                aria-label={TEXT.fullscreen}
                title={TEXT.fullscreen}
              >
                <FullscreenIcon />
              </IconButton>
              <IconButton onClick={onClose} aria-label={TEXT.close} title={TEXT.close}>
                <CloseIcon />
              </IconButton>
            </Box>
          </DialogTitle>
          <DialogContent
            sx={{
              p: 0,
              bgcolor: "black",
              display: "flex",
              flexDirection: "column",
              justifyContent: "center",
            }}
          >
            {failed && <Alert severity="error">{TEXT.videoFailed}</Alert>}
            <video
              ref={videoRef}
              key={event.id}
              src={event.video_url}
              controls
              autoPlay
              playsInline
              muted={muted}
              onError={() => setFailed(true)}
              onLoadStart={() => {
                setFailed(false);
                setPosition(0);
                setDuration(0);
              }}
              onLoadedMetadata={(e) => {
                e.currentTarget.playbackRate = playbackSpeed;
                setDuration(e.currentTarget.duration);
              }}
              onDurationChange={(e) => setDuration(e.currentTarget.duration)}
              onTimeUpdate={(e) => {
                setPosition(e.currentTarget.currentTime);
                // A streamed fragmented MP4 reports its length only as it arrives.
                setDuration(e.currentTarget.duration);
              }}
              onPlay={() => setPlaying(true)}
              onPause={() => setPlaying(false)}
              onRateChange={(e) => setPlaybackSpeed(e.currentTarget.playbackRate)}
              onVolumeChange={(e) => setMuted(e.currentTarget.muted)}
              style={{ width: "100%", maxHeight: fullScreen ? "55vh" : "65vh", display: "block" }}
            />
            <Stack
              direction={{ xs: "column", sm: "row" }}
              spacing={{ xs: 0.5, sm: 1 }}
              alignItems="center"
              justifyContent="center"
              sx={{ py: 1.5, bgcolor: "black", color: "common.white" }}
            >
              <Stack direction="row" alignItems="center" justifyContent="center">
                <IconButton
                  onClick={onPrevious}
                  disabled={!hasPrevious}
                  aria-label={TEXT.previousEvent}
                  title={TEXT.previousEvent}
                  sx={{ color: "inherit", p: 1.5, "&.Mui-disabled": { color: "grey.700" } }}
                >
                  <SkipPreviousIcon sx={{ fontSize: 32 }} />
                </IconButton>
                <IconButton
                  onClick={() => skip(-SKIP_SECONDS)}
                  aria-label={TEXT.skipBack}
                  title={TEXT.skipBack}
                  sx={{ color: "inherit", p: 1.5 }}
                >
                  <Replay10Icon sx={{ fontSize: 40 }} />
                </IconButton>
                <IconButton
                  onClick={togglePlay}
                  aria-label={playing ? TEXT.pause : TEXT.resume}
                  title={playing ? TEXT.pause : TEXT.resume}
                  sx={{ color: "inherit", p: 1.5 }}
                >
                  {playing ? <PauseIcon sx={{ fontSize: 40 }} /> : <PlayArrowIcon sx={{ fontSize: 40 }} />}
                </IconButton>
                <IconButton
                  onClick={() => skip(SKIP_SECONDS)}
                  aria-label={TEXT.skipForward}
                  title={TEXT.skipForward}
                  sx={{ color: "inherit", p: 1.5 }}
                >
                  <Forward10Icon sx={{ fontSize: 40 }} />
                </IconButton>
                <IconButton
                  onClick={onNext}
                  disabled={!hasNext}
                  aria-label={TEXT.nextEvent}
                  title={TEXT.nextEvent}
                  sx={{ color: "inherit", p: 1.5, "&.Mui-disabled": { color: "grey.700" } }}
                >
                  <SkipNextIcon sx={{ fontSize: 32 }} />
                </IconButton>
              </Stack>
              <Stack direction="row" spacing={1} alignItems="center" justifyContent="center">
                <IconButton
                  onClick={toggleMuted}
                  aria-label={muted ? TEXT.unmute : TEXT.mute}
                  title={muted ? TEXT.unmute : TEXT.mute}
                  sx={{ color: "inherit" }}
                >
                  {muted ? <VolumeOffIcon /> : <VolumeUpIcon />}
                </IconButton>
                <Select
                  value={playbackSpeed}
                  onChange={(e) => changePlaybackSpeed(Number(e.target.value))}
                  inputProps={{ "aria-label": TEXT.playbackSpeed }}
                  title={TEXT.playbackSpeed}
                  size="small"
                  sx={{
                    minWidth: 72,
                    color: "inherit",
                    "& .MuiOutlinedInput-notchedOutline": { borderColor: "grey.700" },
                    "& .MuiSvgIcon-root": { color: "inherit" },
                  }}
                >
                  {PLAYBACK_SPEEDS.map((speed) => (
                    <MenuItem key={speed} value={speed}>
                      {speed}x
                    </MenuItem>
                  ))}
                </Select>
                <Typography variant="body2" sx={{ fontVariantNumeric: "tabular-nums", minWidth: 88 }}>
                  {formatClock(position)}
                  {Number.isFinite(duration) && duration > 0 ? ` / ${formatClock(duration)}` : ""}
                </Typography>
              </Stack>
            </Stack>
          </DialogContent>
        </>
      )}
    </Dialog>
  );
}
