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
from dataclasses import dataclass

from . import winput
from .timing import wait_until
from .winput import KeySpec

SEQUENCE = "sequence"
TOGETHER = "together"


@dataclass
class Target:
    """A window to click in the background, at client coordinates of `hwnd`."""
    hwnd: int
    x: int
    y: int
    title: str = ""


def target_at(x: int, y: int, out=winput) -> Target | None:
    """The window under a screen point, as a background target; None if it is mine.

    A posted click goes to exactly one window and is read in that window's own
    client coordinates. v1.5 posted the cursor's screen coordinates to the
    top-level window in focus: the click landed somewhere else in it, or
    outside it. The deepest window under the point is the control I am
    pointing at, and ScreenToClient puts the point in its terms.
    """
    hwnd = out.window_at(x, y)
    if not hwnd or out.is_mine(hwnd):
        return None
    cx, cy = out.screen_to_client(hwnd, x, y)
    title = out.window_title(out.root_of(hwnd)) or out.window_title(hwnd)
    return Target(hwnd, cx, cy, title)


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
        """Sleep, looking at the stop event as I go. False if the run was stopped."""
        return wait_until(time.perf_counter() + seconds, self.stop)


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
        # Cycle n is due at start + n × interval. Sleeping the interval after
        # each cycle added the cycle and the sleep's overshoot to every one:
        # 629 clicks a second at "1 ms". On an absolute schedule a late cycle
        # is paid back by the next wait instead.
        due = time.perf_counter()
        try:
            while not run.stop.is_set():
                cfg = self.config
                if not self._cycle(run, cfg):
                    break
                due += cfg.interval
                now = time.perf_counter()
                if now - due > max(2 * cfg.interval, 0.005):
                    # Far behind — a long sequence of keys, the machine busy for
                    # a moment: start counting from now rather than fire the
                    # missed cycles all at once.
                    due = now
                if not wait_until(due, run.stop):
                    break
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
