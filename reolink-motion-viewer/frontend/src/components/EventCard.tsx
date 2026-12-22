import { useState } from "react";

import Box from "@mui/material/Box";
import Card from "@mui/material/Card";
import CardActionArea from "@mui/material/CardActionArea";
import CardContent from "@mui/material/CardContent";
import CardMedia from "@mui/material/CardMedia";
import Chip from "@mui/material/Chip";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import AccessTimeIcon from "@mui/icons-material/AccessTime";
import ImageNotSupportedOutlinedIcon from "@mui/icons-material/ImageNotSupportedOutlined";
import PlayCircleOutlineIcon from "@mui/icons-material/PlayCircleOutline";
import RefreshIcon from "@mui/icons-material/Refresh";

import type { EventItem } from "../types";
import { CARD_ASPECT, TEXT, THUMB_RETRY_QUERY_PARAM } from "../constants";
import { eventDuration, formatDateTime } from "../utils/datetime";
import { typeColor, typeLabel } from "../utils/labels";

interface Props {
  event: EventItem;
  onPlay: (event: EventItem) => void;
}

export function EventCard({ event, onPlay }: Props) {
  const [thumbnailFailed, setThumbnailFailed] = useState(false);
  const [retryAttempt, setRetryAttempt] = useState(0);
  const duration = eventDuration(event.start, event.end);
  const eventTypes = event.types.map(typeLabel).join(", ");
  const thumbnailUrl = retryAttempt
    ? `${event.thumb_url}${event.thumb_url.includes("?") ? "&" : "?"}${THUMB_RETRY_QUERY_PARAM}=${retryAttempt}`
    : event.thumb_url;

  return (
    <Card variant="outlined" sx={{ height: "100%", position: "relative" }}>
      <CardActionArea onClick={() => onPlay(event)} sx={{ height: "100%" }}>
        {/* Fixed shape keeps the grid aligned; `contain` fits wide dual-lens frames
            inside it rather than cropping half of them away. */}
        <Box sx={{ position: "relative", aspectRatio: `${CARD_ASPECT}`, bgcolor: "black" }}>
          <CardMedia
            component="img"
            image={thumbnailUrl}
            alt={`${event.camera}, ${eventTypes}, ${duration ?? formatDateTime(event.start)}`}
            loading="lazy"
            onError={() => setThumbnailFailed(true)}
            onLoad={() => setThumbnailFailed(false)}
            sx={{
              width: "100%",
              height: "100%",
              objectFit: "contain",
              display: thumbnailFailed ? "none" : "block",
            }}
          />
          {thumbnailFailed ? (
            <Box sx={{ position: "absolute", inset: 0, display: "grid", placeItems: "center" }}>
              <ImageNotSupportedOutlinedIcon sx={{ fontSize: 48, color: "grey.600" }} />
            </Box>
          ) : (
            <PlayCircleOutlineIcon
              sx={{
                position: "absolute",
                inset: 0,
                margin: "auto",
                fontSize: 56,
                color: "rgba(255,255,255,0.85)",
                filter: "drop-shadow(0 2px 6px rgba(0,0,0,0.6))",
              }}
            />
          )}
          {duration && !thumbnailFailed && (
            <Chip
              icon={<AccessTimeIcon />}
              label={duration}
              size="small"
              sx={{ position: "absolute", right: 8, top: 8, bgcolor: "background.paper" }}
            />
          )}
        </Box>
        <CardContent sx={{ py: 1.5 }}>
          <Typography variant="subtitle2" noWrap title={event.camera}>
            {event.camera}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {formatDateTime(event.start)}
          </Typography>
          <Stack direction="row" spacing={0.5} sx={{ mt: 1, flexWrap: "wrap", gap: 0.5 }}>
            {event.types.map((id) => (
              <Chip key={id} size="small" label={typeLabel(id)} color={typeColor(id)} />
            ))}
          </Stack>
        </CardContent>
      </CardActionArea>
      {thumbnailFailed && (
        <IconButton
          onClick={() => {
            setThumbnailFailed(false);
            setRetryAttempt((attempt) => attempt + 1);
          }}
          aria-label={TEXT.retryThumbnail}
          title={TEXT.retryThumbnail}
          sx={{
            position: "absolute",
            left: 8,
            top: 8,
            zIndex: 1,
            bgcolor: "background.paper",
            "&:hover": { bgcolor: "background.paper" },
          }}
        >
          <RefreshIcon />
        </IconButton>
      )}
    </Card>
  );
}
