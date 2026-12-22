"""Reads the add-on version from config.yaml, the single source of truth.

config.yaml sits at the add-on root (one level above this backend package), both in
the repo and inside the container image (/app/config.yaml, backend at /app/backend).
The `version:` line is parsed directly so no YAML dependency is needed.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from . import constants as c


@lru_cache(maxsize=1)
def get_app_version() -> str:
    try:
        path = Path(__file__).resolve().parent.parent / c.CONFIG_YAML_NAME
        match = re.search(c.CONFIG_VERSION_PATTERN, path.read_text(encoding="utf-8"), re.MULTILINE)
        if match:
            return match.group(1)
    except OSError:
        pass
    return c.APP_VERSION_FALLBACK
