"""Waiting, the way every engine here waits.

Measured on this machine (vault: "2026-11-03 - Waits on this machine"):
`Event.wait(t)` never waits less than one 15.6 ms tick, and `time.sleep`
comes back about half a millisecond late and never sleeps less than ~1 ms.

So a wait sleeps in short slices towards an absolute deadline, looking at a
stop event between slices, and asks each sleep for half a millisecond less
than it needs, to land on the deadline instead of after it. When less than
that is left, it returns: a sleep that short would only make it late.
"""
from __future__ import annotations

import threading
import time
from typing import Callable

SLICE = 0.02        # how often a wait looks at its stop event
OVERSHOOT = 0.0005  # how late time.sleep comes back here


def wait_until(deadline: float, stop: threading.Event,
               clock: Callable[[], float] = time.perf_counter,
               sleep: Callable[[float], None] = time.sleep) -> bool:
    """Sleep until `deadline` on `clock`. False if `stop` was set first."""
    while not stop.is_set():
        remaining = deadline - clock()
        if remaining <= OVERSHOOT:
            return True
        sleep(min(remaining - OVERSHOOT, SLICE))
    return False
