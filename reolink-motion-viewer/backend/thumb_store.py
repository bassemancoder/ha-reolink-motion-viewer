"""Thumbnail cache on disk (survives restarts, costs ~no RAM).

Thumbnails are derived data: expensive to make (one NVR playback session plus an ffmpeg
decode each) but cheap to keep. Holding them in memory on a Pi wastes RAM that never
comes back and still loses everything on restart, so they live under /data instead and
the OS page cache keeps the hot ones in memory on its own.
"""
from __future__ import annotations

import asyncio
import os
import re
from contextlib import suppress
from pathlib import Path

from . import constants as c
from .logging_setup import get_logger

_LOGGER = get_logger(__name__)

_UNSAFE = re.compile(r"[^A-Za-z0-9_-]")


def _resolve_root() -> Path:
    """Versioned cache directory, falling back to a temp dir outside the add-on."""
    for candidate in (Path(c.THUMB_DIR), Path(c.THUMB_DIR_FALLBACK)):
        try:
            root = candidate / f"v{c.THUMB_URL_VERSION}"
            root.mkdir(parents=True, exist_ok=True)
            return root
        except OSError:
            continue
    return Path(c.THUMB_DIR_FALLBACK)


class ThumbStore:
    def __init__(self, max_items: int, max_bytes: int) -> None:
        self._max_items = max_items
        self._max_bytes = max_bytes
        self._root = _resolve_root()
        self._lock = asyncio.Lock()
        self._item_count, self._total_bytes = self._evict()
        _LOGGER.info("thumbnail cache at %s", self._root)

    def _path(self, key: str) -> Path:
        return self._root / f"{_UNSAFE.sub('_', key)}{c.THUMB_FILE_SUFFIX}"

    async def get(self, key: str) -> bytes | None:
        return await asyncio.to_thread(self._read, self._path(key))

    async def set(self, key: str, value: bytes) -> None:
        async with self._lock:
            await asyncio.to_thread(self._write, self._path(key), value)
            self._item_count, self._total_bytes = await asyncio.to_thread(
                self._evict
            )

    def has(self, key: str) -> bool:
        return self._path(key).exists()

    def snapshot(self) -> dict[str, int]:
        return {
            "item_count": self._item_count,
            "total_bytes": self._total_bytes,
            "max_items": self._max_items,
            "max_bytes": self._max_bytes,
        }

    async def clear(self) -> dict[str, int]:
        async with self._lock:
            before_count = self._item_count
            before_bytes = self._total_bytes
            self._item_count, self._total_bytes = await asyncio.to_thread(
                self._clear
            )
            return {
                "removed_items": max(0, before_count - self._item_count),
                "removed_bytes": max(0, before_bytes - self._total_bytes),
                "item_count": self._item_count,
                "total_bytes": self._total_bytes,
            }

    @staticmethod
    def _read(path: Path) -> bytes | None:
        try:
            data = path.read_bytes()
        except OSError:
            return None
        with suppress(OSError):
            os.utime(path)  # keep least-recently-*used* ordering, not just written
        return data

    @staticmethod
    def _write(path: Path, value: bytes) -> None:
        temp = path.with_suffix(c.THUMB_TEMP_SUFFIX)
        try:
            temp.write_bytes(value)
            os.replace(temp, path)  # atomic: a half-written file is never served
        except OSError as err:
            _LOGGER.warning("could not cache thumbnail %s: %s", path.name, err)
            with suppress(OSError):
                temp.unlink()

    def _entries(self) -> list[tuple[float, int, Path]]:
        try:
            return sorted(
                (p.stat().st_mtime, p.stat().st_size, p)
                for p in self._root.glob(f"*{c.THUMB_FILE_SUFFIX}")
            )
        except OSError:
            return []

    def _measure(self) -> tuple[int, int]:
        entries = self._entries()
        return len(entries), sum(size for _mtime, size, _path in entries)

    def _evict(self) -> tuple[int, int]:
        entries = self._entries()
        count = len(entries)
        total = sum(size for _mtime, size, _path in entries)
        for _mtime, size, path in entries:  # oldest first
            if count <= self._max_items and total <= self._max_bytes:
                break
            with suppress(OSError):
                path.unlink()
                count -= 1
                total -= size
        return count, total

    def _clear(self) -> tuple[int, int]:
        for suffix in (c.THUMB_FILE_SUFFIX, c.THUMB_TEMP_SUFFIX):
            for path in self._root.glob(f"*{suffix}"):
                with suppress(OSError):
                    path.unlink()
        return self._measure()


def create_thumb_store(max_items: int, max_bytes: int) -> ThumbStore:
    return ThumbStore(max_items, max_bytes)
