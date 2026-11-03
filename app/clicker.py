"""The clicker: one run at a time, on its own thread, driven by a ClickerConfig.

The window owns the config and reads the counters; it never touches the
thread, and the thread never touches the window. Each run gets its own stop
event, so a run that is still asleep when I start the next one wakes up to
its own stop and leaves — v1.5 shared one `running` flag, and a quick
stop-and-start left two loops clicking.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass

from . import winput


@dataclass
class Target:
    """A window to click in the background, at client coordinates of `hwnd`."""
    hwnd: int
    x: int
    y: int
    title: str = ""


@dataclass
class ClickerConfig:
    """What a run does. The window may change it while a run is going."""
    interval: float = 0.1          # seconds between cycles
    clicks_per_cycle: int = 1
    button: str = "left"
    target: Target | None = None   # None clicks wherever the cursor is


class _Run:
    def __init__(self):
        self.stop = threading.Event()
        self.clicks = 0
        self.started_at = time.perf_counter()
        self.stopped_at: float | None = None
        self.reason = ""           # why the run ended by itself, if it did
        self.thread: threading.Thread | None = None


class Clicker:
    """Starts and stops runs. `out` is what sends input: winput, or a fake in tests."""

    def __init__(self, config: ClickerConfig | None = None, out=winput):
        self.config = config or ClickerConfig()
        self._out = out
        self._run: _Run | None = None
        self._last = _Run()
        self._last.stopped_at = self._last.started_at

    @property
    def running(self) -> bool:
        run = self._run
        return run is not None and not run.stop.is_set()

    @property
    def clicks(self) -> int:
        return self._last.clicks

    @property
    def elapsed(self) -> float:
        run = self._last
        return (run.stopped_at or time.perf_counter()) - run.started_at

    @property
    def stop_reason(self) -> str:
        """Why the last run ended by itself ("target-gone"), or "" if I stopped it."""
        return self._last.reason

    def start(self) -> None:
        self.stop()
        run = _Run()
        self._run = self._last = run
        run.thread = threading.Thread(target=self._loop, args=(run,), name="clicker", daemon=True)
        run.thread.start()

    def stop(self) -> None:
        run, self._run = self._run, None
        if run is not None and not run.stop.is_set():
            run.stopped_at = time.perf_counter()
            run.stop.set()

    def _loop(self, run: _Run) -> None:
        try:
            while not run.stop.is_set():
                cfg = self.config
                if not self._cycle(run, cfg):
                    break
                if cfg.interval > 0:
                    time.sleep(cfg.interval)
        finally:
            if not run.stop.is_set():
                run.stopped_at = time.perf_counter()
                run.stop.set()

    def _cycle(self, run: _Run, cfg: ClickerConfig) -> bool:
        """One cycle of clicks. False ends the run."""
        target = cfg.target
        if target is None:
            run.clicks += self._out.click(cfg.button, cfg.clicks_per_cycle)
            return True
        if not self._out.is_window(target.hwnd):
            run.reason = "target-gone"
            return False
        for _ in range(cfg.clicks_per_cycle):
            self._out.post_click(target.hwnd, target.x, target.y, cfg.button)
        run.clicks += cfg.clicks_per_cycle
        return True
