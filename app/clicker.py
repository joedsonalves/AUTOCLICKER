"""The clicker: one run at a time, on its own thread, driven by a ClickerConfig.

The window owns the config and reads the counters; it never touches the
thread, and the thread never touches the window. Each run gets its own stop
event, so a run that is still asleep when I start the next one wakes up to
its own stop and leaves — v1.5 shared one `running` flag, and a quick
stop-and-start left two loops clicking.

A cycle clicks, presses keys, or both:

- *sequence*: the clicks, then each key in order — down, hold, up — with a
  gap before every key;
- *together*: every key goes down, the clicks happen while they are held,
  and the keys come up in reverse order after the hold (Shift+click, or a
  chord when the mouse is off).

Every key a run pressed is released when the run ends, however it ends.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from . import winput

SEQUENCE = "sequence"
TOGETHER = "together"

_SLICE = 0.02  # how often a wait looks at its stop event


@dataclass(frozen=True)
class KeySpec:
    """A key as the hook saw it, so it goes out exactly the same way."""
    vk: int
    scan: int = 0
    extended: bool = False
    name: str = ""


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
    mouse_enabled: bool = True
    clicks_per_cycle: int = 1
    button: str = "left"
    target: Target | None = None   # None clicks wherever the cursor is
    keys_enabled: bool = False
    keys: tuple[KeySpec, ...] = ()
    key_mode: str = SEQUENCE
    # A game reads a held key once per frame, 33 ms apart at 30 fps; 50 ms is
    # down across at least one frame boundary even there.
    key_hold: float = 0.05         # seconds a key stays down
    key_gap: float = 0.05          # seconds before each key of a sequence

    @property
    def active_keys(self) -> tuple[KeySpec, ...]:
        return self.keys if self.keys_enabled else ()

    @property
    def has_work(self) -> bool:
        """Whether a cycle would do anything at all."""
        return self.mouse_enabled or bool(self.active_keys)


class _Run:
    def __init__(self):
        self.stop = threading.Event()
        self.clicks = 0
        self.keys = 0
        self.held: list[tuple[KeySpec, int]] = []  # (key, hwnd it went to; 0 = SendInput)
        self.started_at = time.perf_counter()
        self.stopped_at: float | None = None
        self.reason = ""           # why the run ended by itself, if it did
        self.thread: threading.Thread | None = None

    def wait(self, seconds: float) -> bool:
        """Sleep, looking at the stop event as I go. False if the run was stopped.

        The end is absolute, so the overshoot of each short sleep does not
        add up; and it is never Event.wait, which cannot wait less than a
        15.6 ms tick on Windows.
        """
        end = time.perf_counter() + seconds
        while not self.stop.is_set():
            remaining = end - time.perf_counter()
            if remaining <= 0:
                return True
            time.sleep(min(remaining, _SLICE))
        return False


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
    def keys(self) -> int:
        """Key presses in the last run."""
        return self._last.keys

    @property
    def elapsed(self) -> float:
        run = self._last
        return (run.stopped_at or time.perf_counter()) - run.started_at

    @property
    def stop_reason(self) -> str:
        """Why the last run ended by itself ("target-gone"), or "" if I stopped it."""
        return self._last.reason

    def start(self) -> None:
        # The last run lets go of its keys before this one can press them again.
        self.stop(wait=0.2)
        run = _Run()
        self._run = self._last = run
        run.thread = threading.Thread(target=self._loop, args=(run,), name="clicker", daemon=True)
        run.thread.start()

    def stop(self, wait: float = 0.0) -> None:
        """Stop the run; with `wait`, also give it that long to release its keys."""
        run, self._run = self._run, None
        if run is None:
            return
        if not run.stop.is_set():
            run.stopped_at = time.perf_counter()
            run.stop.set()
        if wait and run.thread is not None and run.thread is not threading.current_thread():
            run.thread.join(wait)

    def _loop(self, run: _Run) -> None:
        try:
            while not run.stop.is_set():
                cfg = self.config
                if not self._cycle(run, cfg):
                    break
                run.wait(cfg.interval)
        finally:
            for key, hwnd in reversed(run.held):
                self._send_key(key, False, hwnd)
            run.held.clear()
            if not run.stop.is_set():
                run.stopped_at = time.perf_counter()
                run.stop.set()

    def _cycle(self, run: _Run, cfg: ClickerConfig) -> bool:
        """One cycle. False ends the run."""
        target = cfg.target
        if target is not None and not self._out.is_window(target.hwnd):
            run.reason = "target-gone"
            return False
        keys = cfg.active_keys
        if keys and cfg.key_mode == TOGETHER:
            for key in keys:
                self._press(run, key, True, target)
            if cfg.mouse_enabled:
                self._clicks(run, cfg)
            run.wait(cfg.key_hold)
            for key in reversed(keys):
                self._press(run, key, False, target)
            return True
        if cfg.mouse_enabled:
            self._clicks(run, cfg)
        for i, key in enumerate(keys):
            if (i or cfg.mouse_enabled) and not run.wait(cfg.key_gap):
                return True
            self._press(run, key, True, target)
            run.wait(cfg.key_hold)
            self._press(run, key, False, target)
        return True

    def _clicks(self, run: _Run, cfg: ClickerConfig) -> None:
        target = cfg.target
        if target is None:
            run.clicks += self._out.click(cfg.button, cfg.clicks_per_cycle)
            return
        for _ in range(cfg.clicks_per_cycle):
            self._out.post_click(target.hwnd, target.x, target.y, cfg.button)
        run.clicks += cfg.clicks_per_cycle

    def _press(self, run: _Run, key: KeySpec, down: bool, target: Target | None) -> None:
        hwnd = target.hwnd if target is not None else 0
        self._send_key(key, down, hwnd)
        if down:
            run.held.append((key, hwnd))
            run.keys += 1
        elif (key, hwnd) in run.held:
            run.held.remove((key, hwnd))

    def _send_key(self, key: KeySpec, down: bool, hwnd: int) -> None:
        if hwnd:
            self._out.post_key(hwnd, key.vk, down, key.scan, key.extended)
        else:
            self._out.send_key(key.vk, down, key.scan, key.extended)
