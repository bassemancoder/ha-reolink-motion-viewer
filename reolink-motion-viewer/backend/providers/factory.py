"""Construct the recording provider selected in add-on settings."""
from __future__ import annotations

from .. import constants as c
from ..settings import Settings
from .base import RecordingProvider
from .reolink import ReolinkProvider


def create_provider(settings: Settings) -> RecordingProvider:
    if settings.provider == c.PROVIDER_REOLINK:
        return ReolinkProvider(settings)
    raise ValueError(f"Unsupported recording provider: {settings.provider}")
