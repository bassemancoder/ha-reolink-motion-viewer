import { useState } from "react";

import Box from "@mui/material/Box";
import Stack from "@mui/material/Stack";

import { GRID_MIN_CARD_WIDTH } from "../constants";
import type { EventItem } from "../types";
import { groupEventsByDay } from "../utils/grouping";
import { DayDivider } from "./DayDivider";
import { EventCard } from "./EventCard";

interface Props {
  events: EventItem[];
  onPlay: (event: EventItem) => void;
}

export function EventGrid({ events, onPlay }: Props) {
  const groups = groupEventsByDay(events);
  const [collapsed, setCollapsed] = useState<Set<string>>(new Set());

  const toggle = (key: string) =>
    setCollapsed((prev) => {
      const next = new Set(prev);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });

  return (
    <Stack spacing={2}>
      {groups.map((group) => {
        const isCollapsed = collapsed.has(group.key);
        return (
          <Box key={group.key}>
            <DayDivider
              label={group.label}
              count={group.events.length}
              collapsed={isCollapsed}
              onToggle={() => toggle(group.key)}
            />
            {!isCollapsed && (
              <Box
                sx={{
                  display: "grid",
                  gap: 2,
                  gridTemplateColumns: `repeat(auto-fill, minmax(${GRID_MIN_CARD_WIDTH}px, 1fr))`,
                }}
              >
                {group.events.map((event) => (
                  <EventCard key={event.id} event={event} onPlay={onPlay} />
                ))}
              </Box>
            )}
          </Box>
        );
      })}
    </Stack>
  );
}
