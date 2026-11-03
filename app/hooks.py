"""The global keyboard hook: the one place where the app listens to every key.

pynput installs the hook and runs its message loop. I do all the work inside
its win32_event_filter, which sees the raw KBDLLHOOKSTRUCT and is the only
place where an event can be swallowed, and I return False from it, so pynput
never builds key objects or calls a callback of its own.

The filter runs on the hook's thread, inside Windows' low-level hook. It has
to be quick, it never touches Tk — it hands an event to `post` and the
window picks it up from its own thread — and it never raises: pynput stops a
listener whose callback raises, and the hotkeys would die without a word.

What `post` receives:

- a hotkey's action, a string ("toggle", "faster", ...);
- ("captured", KeySpec) when a key slot asked for the next key;
- ("capture-cancelled",) when that was Esc;
- ("capture-refused", name) when it was one of the app's own hotkeys.

While something records, every other key also goes to `tap(vk, scan,
extended, down)`. The mouse has a hook of its own, `MouseHook`, which only
runs while something needs it.
"""
from __future__ import annotations

import logging
import time
from typing import Callable, Iterable

from pynput import keyboard, mouse
from pynput._util.win32 import SystemHook

from . import winput
from .winput import KeySpec

log = logging.getLogger(__name__)

WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104   # F10 and anything pressed with Alt arrive as system keys
WM_SYSKEYUP = 0x0105
KEY_DOWN = (WM_KEYDOWN, WM_SYSKEYDOWN)
KEY_UP = (WM_KEYUP, WM_SYSKEYUP)

LLKHF_EXTENDED = 0x01

VK_ESCAPE = 0x1B
VK_LCONTROL = 0xA2
VK_F6, VK_F7, VK_F8, VK_F9, VK_F10 = 0x75, 0x76, 0x77, 0x78, 0x79

# AltGr on an ABNT2 keyboard sends a left Ctrl first, with this scan code,
# then the right Alt. Only the right Alt is the key I pressed.
ALTGR_FAKE_CTRL_SCAN = 0x21D


def wait_until_hooked(listener, timeout: float = 1.0) -> bool:
    """Block until a pynput listener's Windows hook really exists.

    `listener.wait()` returns when pynput marks itself ready, and pynput does
    that *before* it calls SetWindowsHookEx: an event in that gap goes past
    the hook unseen. The hook registers itself under its thread's id, and its
    handle is set once Windows has installed it.
    """
    deadline = time.perf_counter() + timeout
    while time.perf_counter() < deadline:
        hook = SystemHook._HOOKS.get(listener.ident)
        if hook is not None and hook._hook:
            return True
        time.sleep(0.002)
    return False


class KeyboardHook:
    """Hotkeys, swallowed so that the app in focus never sees them, and key capture.

    `hotkeys` maps a virtual key to the action posted when it goes down. Windows
    repeats a held key at the keyboard's rate, and a toggle must fire once per
    press, so only the keys in `repeating` fire again while held.
    """

    def __init__(self, post: Callable[[object], None], hotkeys: dict[int, str],
                 repeating: Iterable[int] = ()):
        self._post = post
        self._hotkeys = dict(hotkeys)
        self._repeating = frozenset(repeating)
        self._held: set[int] = set()
        self._swallow_up: set[int] = set()
        self._capturing = False
        self._listener = None
        #: Called with (vk, scan, extended, down) for every key that is neither
        #: mine nor a hotkey, while something records.
        self.tap: Callable[[int, int, bool, bool], None] | None = None

    def start(self) -> None:
        self._listener = keyboard.Listener(win32_event_filter=self._filter)
        self._listener.start()
        self._listener.wait()
        if not wait_until_hooked(self._listener):
            log.warning("keyboard hook not confirmed after 1 s")

    def stop(self) -> None:
        listener, self._listener = self._listener, None
        if listener is not None:
            listener.stop()

    @property
    def alive(self) -> bool:
        return self._listener is not None and self._listener.running

    def capture_next_key(self) -> None:
        """The next key pressed fills a slot instead of doing anything else."""
        self._capturing = True

    def cancel_capture(self) -> None:
        self._capturing = False

    @property
    def capturing(self) -> bool:
        return self._capturing

    def _filter(self, msg, data) -> bool:
        listener = self._listener
        try:
            swallow = self.handle(msg, data.vkCode, data.scanCode, data.flags,
                                  data.dwExtraInfo or 0)
        except Exception:
            log.exception("keyboard hook")
            swallow = False
        if swallow and listener is not None:
            listener.suppress_event()  # raises; pynput answers the hook with 1
        return False

    def handle(self, msg: int, vk: int, scan: int, flags: int, extra: int) -> bool:
        """What one keyboard event means. True swallows it system-wide."""
        if extra == winput.INJECTED_TAG:
            return False  # a key I pressed myself is never a hotkey nor a capture
        down = msg in KEY_DOWN
        if vk in self._swallow_up:
            # A captured key still held: its repeats and its release go nowhere.
            if not down:
                self._swallow_up.discard(vk)
            return True
        if down and self._capturing:
            return self._capture(vk, scan, flags)
        action = self._hotkeys.get(vk)
        if action is None:
            tap = self.tap
            if tap is not None:
                tap(vk, scan, bool(flags & LLKHF_EXTENDED), down)
            return False
        if down:
            if vk not in self._held or vk in self._repeating:
                self._held.add(vk)
                self._post(action)
        elif msg in KEY_UP:
            self._held.discard(vk)
        return True

    def _capture(self, vk: int, scan: int, flags: int) -> bool:
        # Whatever happens to this key, its release goes nowhere either:
        # a Space reaching the window would press the slot's button again.
        self._swallow_up.add(vk)
        if vk == VK_LCONTROL and scan == ALTGR_FAKE_CTRL_SCAN:
            return True  # wait for the right Alt that follows
        if vk == VK_ESCAPE:
            self._capturing = False
            self._post(("capture-cancelled",))
            return True
        if vk in self._hotkeys:
            self._post(("capture-refused", winput.key_name(vk)))
            return True
        extended = bool(flags & LLKHF_EXTENDED)
        scan &= 0xFF
        self._capturing = False
        self._post(("captured", KeySpec(vk, scan, extended, winput.key_name(vk, scan, extended))))
        return True


class MouseHook:
    """The mouse, listened to only while something needs it.

    A global mouse hook runs Python on every movement of the mouse, so it is
    started for a recording and stopped right after, never left on.
    `sink(msg, x, y, data)` receives every event that is not mine (the raw
    window message, the screen point and the hook's mouseData); returning
    True swallows the event system-wide.
    """

    def __init__(self, sink: Callable[[int, int, int, int], bool]):
        self._sink = sink
        self._listener = None

    @property
    def alive(self) -> bool:
        return self._listener is not None and self._listener.running

    def start(self) -> None:
        if self._listener is not None:
            return
        self._listener = mouse.Listener(win32_event_filter=self._filter)
        self._listener.start()
        self._listener.wait()
        if not wait_until_hooked(self._listener):
            log.warning("mouse hook not confirmed after 1 s")

    def stop(self) -> None:
        listener, self._listener = self._listener, None
        if listener is not None:
            listener.stop()

    def _filter(self, msg, data) -> bool:
        listener = self._listener
        try:
            if (data.dwExtraInfo or 0) == winput.INJECTED_TAG:
                return False  # my own clicks and moves are never recorded
            swallow = bool(self._sink(msg, data.pt.x, data.pt.y, data.mouseData))
        except Exception:
            log.exception("mouse hook")
            swallow = False
        if swallow and listener is not None:
            listener.suppress_event()
        return False
