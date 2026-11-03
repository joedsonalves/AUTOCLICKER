"""The player: replays a capture with its own timing, on its own thread.

Event *n* of pass *k* goes out at `start_of_pass + t / speed`, an absolute
deadline, so the overshoot of one wait never adds up over a long capture.
A pass lasts the whole capture, including the pause I left before stopping
the recording, so a loop keeps my rhythm between passes.

Clicks and wheel turns move the cursor to where they happened first: a
capture recorded without moves still clicks in the right places. Every key
and button the playback holds is released when it ends, however it ends —
including the ones a capture from elsewhere leaves down at its end.
"""
from __future__ import annotations

import threading
import time
from typing import Callable

from . import winput
from .capture import Button, Capture, Key, Move, Wheel
from .timing import wait_until

SPEEDS = (0.25, 0.5, 1.0, 2.0, 4.0)

# A pass never lasts less than this: a capture whose events all sit at t=0
# (one written by hand, say), played in a loop, would otherwise flood the
# input queue with no pause at all.
MIN_PASS = 0.05


class _Run:
    def __init__(self, capture: Capture, repeats: int, speed: float, loop: bool):
        self.capture = capture
        self.repeats = max(1, int(repeats))
        self.speed = speed if speed > 0 else 1.0
        self.loop = loop
        self.stop = threading.Event()
        self.thread: threading.Thread | None = None
        self.repetition = 0        # the pass being played, from 1
        self.index = 0             # events sent in this pass
        self.reason = ""           # "done" when it played to the end
        self.keys_down: list = []  # (vk, scan, extended), in the order pressed
        self.buttons_down: list[str] = []


class Player:
    """Plays one capture at a time. `out` is what sends input: winput, or a fake in tests."""

    def __init__(self, out=winput, clock: Callable[[], float] = time.perf_counter,
                 sleep: Callable[[float], None] = time.sleep):
        self._out = out
        self._clock = clock
        self._sleep = sleep
        self._run: _Run | None = None
        self._last: _Run | None = None

    @property
    def playing(self) -> bool:
        run = self._run
        return run is not None and not run.stop.is_set()

    @property
    def progress(self) -> tuple[int, int, int]:
        """(pass being played, events sent in it, events in the capture)."""
        run = self._last
        if run is None:
            return 0, 0, 0
        return run.repetition, run.index, len(run.capture.events)

    @property
    def stop_reason(self) -> str:
        """"done" if the last playback reached its end, "" if it was stopped."""
        return self._last.reason if self._last else ""

    def play(self, capture: Capture, repeats: int = 1, speed: float = 1.0,
             loop: bool = False) -> None:
        self.stop(wait=0.2)
        run = _Run(capture, repeats, speed, loop)
        self._run = self._last = run
        run.thread = threading.Thread(target=self._loop, args=(run,), name="player", daemon=True)
        run.thread.start()

    def stop(self, wait: float = 0.0) -> None:
        """Stop playing; with `wait`, also give the run that long to let go of what it holds."""
        run, self._run = self._run, None
        if run is None:
            return
        run.stop.set()
        if wait and run.thread is not None and run.thread is not threading.current_thread():
            run.thread.join(wait)

    # --- the run ----------------------------------------------------------

    def _wait_until(self, run: _Run, deadline: float) -> bool:
        return wait_until(deadline, run.stop, self._clock, self._sleep)

    def _loop(self, run: _Run) -> None:
        capture = run.capture
        screen = self._screen()
        try:
            while run.loop or run.repetition < run.repeats:
                run.repetition += 1
                run.index = 0
                start = self._clock()
                for event in capture.events:
                    if not self._wait_until(run, start + event.t / run.speed):
                        return
                    self._send(run, event, screen)
                    run.index += 1
                if not self._wait_until(run, start + max(capture.duration, MIN_PASS) / run.speed):
                    return
                if not capture.events and run.loop:
                    return  # an empty capture would loop on nothing forever
            run.reason = "done"
        finally:
            self._release(run)
            run.stop.set()

    def _screen(self):
        try:
            return self._out.virtual_screen()
        except AttributeError:
            return None

    def _send(self, run: _Run, event, screen) -> None:
        out = self._out
        if isinstance(event, Move):
            out.move_to(event.x, event.y, screen)
        elif isinstance(event, Button):
            out.move_to(event.x, event.y, screen)
            out.mouse_button(event.button, event.down)
            if event.down:
                run.buttons_down.append(event.button)
            elif event.button in run.buttons_down:
                run.buttons_down.remove(event.button)
        elif isinstance(event, Wheel):
            out.move_to(event.x, event.y, screen)
            out.wheel(event.delta, event.horizontal)
        elif isinstance(event, Key):
            out.send_key(event.vk, event.down, event.scan, event.extended)
            key = (event.vk, event.scan, event.extended)
            if event.down:
                if key not in run.keys_down:
                    run.keys_down.append(key)
            elif key in run.keys_down:
                run.keys_down.remove(key)

    def _release(self, run: _Run) -> None:
        for vk, scan, extended in reversed(run.keys_down):
            self._out.send_key(vk, False, scan, extended)
        for button in reversed(run.buttons_down):
            self._out.mouse_button(button, False)
        run.keys_down.clear()
        run.buttons_down.clear()
