"""Reolink recording offsets and FLV playback URL handling."""
from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from . import constants as c


def seek_offset_at(recording_id: str, when: datetime) -> int:
    recording_start = datetime.strptime(
        recording_id, c.NVR_FILENAME_FORMAT
    ).replace(tzinfo=UTC)
    offset = (when.astimezone(UTC) - recording_start).total_seconds()
    return max(0, int(offset))


def with_seek(source_url: str, offset: int) -> str:
    parsed = urlparse(source_url)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query[c.FLV_SEEK_PARAM] = str(offset)
    return urlunparse(
        (
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            urlencode(query),
            parsed.fragment,
        )
    )
