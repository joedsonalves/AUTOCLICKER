"""Waiting, the way every engine here waits.

Measured on this machine (vault: "2026-11-03 - Waits on this machine"):
`Event.wait(t)` never waits less than one 15.6 ms tick, and `time.sleep`
overshoots by about half a millisecond. So a wait sleeps in short slices
towards an absolute deadline, looking at a stop event between slices: the
overshoot of one slice is absorbed by the next, and a stop is noticed within
one slice.
"""
from __future__ import annotations

import threading
import time
from typing import Callable

SLICE = 0.02  # how often a wait looks at its stop event


def wait_until(deadline: float, stop: threading.Event,
               clock: Callable[[], float] = time.perf_counter,
               sleep: Callable[[float], None] = time.sleep) -> bool:
    """Sleep until `deadline` on `clock`. False if `stop` was set first."""
    while not stop.is_set():
        remaining = deadline - clock()
        if remaining <= 0:
            return True
        sleep(min(remaining, SLICE))
    return False
