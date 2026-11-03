"""The recorder: turns what the hooks see into a Capture.

The keyboard hook taps every key that is neither mine nor a hotkey into
`on_key`, and the mouse hook sends every mouse event that is not mine to
`on_mouse`; both run on their hooks' threads, so everything here is quick
and behind a lock.

What it leaves out, on purpose:

- **my own window.** A click, a wheel turn or a move over any window of this
  process, and a key typed while one of them is in front, is the autoclicker
  being operated, not the thing being recorded; replaying a click on my own
  Stop button would be a disaster.
- **nothing that would leave something held.** A release is recorded
  whenever its press was, wherever it happens, so a replay never leaves a
  button or a key down; a release whose press was not recorded is dropped.
- **most of the moves.** A mouse reports up to 1000 positions a second; one
  every 5 ms is plenty to replay a path, and every button and wheel event
  carries its own position anyway. The last position is always kept.
"""
from __future__ import annotations

import threading
import time
from datetime import datetime
from typing import Callable

from . import winput
from .capture import Button, Capture, Key, Move, Wheel

WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN, WM_LBUTTONUP = 0x0201, 0x0202
WM_RBUTTONDOWN, WM_RBUTTONUP = 0x0204, 0x0205
WM_MBUTTONDOWN, WM_MBUTTONUP = 0x0207, 0x0208
WM_MOUSEWHEEL = 0x020A
WM_XBUTTONDOWN, WM_XBUTTONUP = 0x020B, 0x020C
WM_MOUSEHWHEEL = 0x020E

_BUTTON_MESSAGES = {
    WM_LBUTTONDOWN: ("left", True), WM_LBUTTONUP: ("left", False),
    WM_RBUTTONDOWN: ("right", True), WM_RBUTTONUP: ("right", False),
    WM_MBUTTONDOWN: ("middle", True), WM_MBUTTONUP: ("middle", False),
}

MOVE_SPACING = 0.005  # seconds between two recorded moves


def _mine_at(x: int, y: int) -> bool:
    return winput.is_mine(winput.window_at(x, y))


def _mine_in_front() -> bool:
    return winput.is_mine(winput.foreground_window())


class Recorder:
    def __init__(self, record_moves: bool = True,
                 mine_at: Callable[[int, int], bool] = _mine_at,
                 mine_in_front: Callable[[], bool] = _mine_in_front,
                 clock: Callable[[], float] = time.perf_counter,
                 screen: Callable[[], tuple] = winput.virtual_screen):
        self.record_moves = record_moves
        self._mine_at = mine_at
        self._mine_in_front = mine_in_front
        self._clock = clock
        self._screen = screen
        self._lock = threading.Lock()
        self.recording = False
        self._reset()

    def _reset(self) -> None:
        self._events: list = []
        self._t0 = 0.0
        self._last_move_t = -1.0
        self._pending_move: Move | None = None
        self._buttons_down: set[str] = set()   # recorded presses waiting for their release
        self._buttons_skipped: set[str] = set()
        self._keys_down: set[int] = set()
        self._keys_skipped: set[int] = set()
        self.counts = {"moves": 0, "clicks": 0, "wheels": 0, "keys": 0}
        self._started_at = ""
        self._screen_at_start = (0, 0, 0, 0)

    # --- lifecycle --------------------------------------------------------

    def start(self) -> None:
        with self._lock:
            self._reset()
            self._screen_at_start = tuple(self._screen())
            self._started_at = datetime.now().isoformat(timespec="seconds")
            self._t0 = self._clock()
            self.recording = True

    def stop(self) -> Capture:
        with self._lock:
            self.recording = False
            duration = self._clock() - self._t0
            if self._pending_move is not None:
                self._append(self._pending_move)
                self._pending_move = None
            events = sorted(self._events, key=lambda e: e.t)
        return Capture(events, max(duration, events[-1].t if events else 0.0),
                       self._screen_at_start, self._started_at)

    @property
    def elapsed(self) -> float:
        return self._clock() - self._t0 if self.recording else 0.0

    # --- what the hooks send ----------------------------------------------

    def on_key(self, vk: int, scan: int, extended: bool, down: bool) -> None:
        if not self.recording:
            return
        t = self._clock() - self._t0
        with self._lock:
            if not self.recording:
                return
            if down:
                if vk in self._keys_skipped:
                    return  # a key pressed in my window, still repeating
                if vk not in self._keys_down and self._mine_in_front():
                    self._keys_skipped.add(vk)
                    return
                if vk not in self._keys_down:
                    self.counts["keys"] += 1
                self._keys_down.add(vk)
            else:
                if vk in self._keys_skipped:
                    self._keys_skipped.discard(vk)
                    return
                if vk not in self._keys_down:
                    return  # pressed before the recording started
                self._keys_down.discard(vk)
            self._append(Key(t, vk, scan & 0x1FF, extended, down))

    def on_mouse(self, msg: int, x: int, y: int, data: int) -> bool:
        if not self.recording:
            return False
        t = self._clock() - self._t0
        if msg == WM_MOUSEMOVE:
            if self.record_moves:
                self._move(t, x, y)
            return False
        if msg in _BUTTON_MESSAGES:
            button, down = _BUTTON_MESSAGES[msg]
        elif msg in (WM_XBUTTONDOWN, WM_XBUTTONUP):
            button, down = ("x1" if (data >> 16) & 0xFFFF == 1 else "x2"), msg == WM_XBUTTONDOWN
        elif msg in (WM_MOUSEWHEEL, WM_MOUSEHWHEEL):
            self._wheel(t, x, y, data, msg == WM_MOUSEHWHEEL)
            return False
        else:
            return False
        self._button(t, x, y, button, down)
        return False

    # --- the rules --------------------------------------------------------

    def _append(self, event) -> None:
        self._events.append(event)

    def _move(self, t: float, x: int, y: int) -> None:
        mine = self._mine_at(x, y)
        with self._lock:
            if not self.recording or mine:
                return
            move = Move(t, x, y)
            if t - self._last_move_t >= MOVE_SPACING - 1e-9:
                self._append(move)
                self.counts["moves"] += 1
                self._last_move_t = t
                self._pending_move = None
            else:
                self._pending_move = move

    def _button(self, t: float, x: int, y: int, button: str, down: bool) -> None:
        mine = self._mine_at(x, y) if down else False
        with self._lock:
            if not self.recording:
                return
            if down:
                if mine:
                    self._buttons_skipped.add(button)
                    return
                self._buttons_down.add(button)
                self.counts["clicks"] += 1
            else:
                if button in self._buttons_skipped:
                    self._buttons_skipped.discard(button)
                    return
                if button not in self._buttons_down:
                    return
                self._buttons_down.discard(button)
            self._append(Button(t, x, y, button, down))

    def _wheel(self, t: float, x: int, y: int, data: int, horizontal: bool) -> None:
        delta = (data >> 16) & 0xFFFF
        if delta >= 0x8000:
            delta -= 0x10000
        mine = self._mine_at(x, y)
        with self._lock:
            if not self.recording or mine or not delta:
                return
            self.counts["wheels"] += 1
            self._append(Wheel(t, x, y, delta, horizontal))
