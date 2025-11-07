"""Instrumentation helpers for latency and observability."""

from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Dict

from askdocs.utils.logging import get_logger


logger = get_logger(__name__)


@contextmanager
def track_latency(event_name: str, metadata: Dict[str, str] | None = None):
    """Context manager that measures latency and logs the result."""

    start = time.perf_counter()
    try:
        yield
    finally:
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "latency",
            event=event_name,
            duration_ms=duration_ms,
            **(metadata or {}),
        )

