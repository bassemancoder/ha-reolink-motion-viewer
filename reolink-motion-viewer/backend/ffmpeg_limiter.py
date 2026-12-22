"""Priority-aware concurrency limit for ffmpeg-backed media work."""
from __future__ import annotations

import asyncio
import heapq
import itertools
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass


@dataclass(order=True)
class _Waiter:
    priority: int
    sequence: int


class FfmpegLimiter:
    def __init__(self, limit: int) -> None:
        if limit < 1:
            raise ValueError("ffmpeg limit must be at least 1")
        self._limit = limit
        self._active = 0
        self._condition = asyncio.Condition()
        self._sequence = itertools.count()
        self._waiters: list[_Waiter] = []

    @property
    def limit(self) -> int:
        return self._limit

    @property
    def active(self) -> int:
        return self._active

    def snapshot(self) -> dict[str, int]:
        return {
            "limit": self._limit,
            "active": self._active,
            "queued": len(self._waiters),
        }

    async def _acquire(self, priority: int) -> None:
        waiter = _Waiter(priority, next(self._sequence))
        async with self._condition:
            heapq.heappush(self._waiters, waiter)
            try:
                await self._condition.wait_for(
                    lambda: self._active < self._limit
                    and self._waiters[0] is waiter
                )
            except BaseException:
                self._waiters.remove(waiter)
                heapq.heapify(self._waiters)
                self._condition.notify_all()
                raise
            heapq.heappop(self._waiters)
            self._active += 1
            self._condition.notify_all()

    async def _release(self) -> None:
        async with self._condition:
            self._active -= 1
            self._condition.notify_all()

    @asynccontextmanager
    async def slot(self, priority: int) -> AsyncIterator[None]:
        await self._acquire(priority)
        try:
            yield
        finally:
            await self._release()
