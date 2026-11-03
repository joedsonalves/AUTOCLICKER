"""The global keyboard hook: the one place where the app listens to every key.

pynput installs the hook and runs its message loop. I do all the work inside
its win32_event_filter, which sees the raw KBDLLHOOKSTRUCT and is the only
place where an event can be swallowed, and I return False from it, so pynput
never builds key objects or calls a callback of its own.

The filter runs on the hook's thread, inside Windows' low-level hook. It has
to be quick, it never touches Tk — it hands an action to `post` and the
window picks it up from its own thread — and it never raises: pynput stops a
listener whose callback raises, and the hotkeys would die without a word.
"""
from __future__ import annotations

import logging
import time
from typing import Callable, Iterable

from pynput import keyboard
from pynput._util.win32 import SystemHook

from . import winput

log = logging.getLogger(__name__)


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

WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104   # F10 and anything pressed with Alt arrive as system keys
WM_SYSKEYUP = 0x0105
KEY_DOWN = (WM_KEYDOWN, WM_SYSKEYDOWN)
KEY_UP = (WM_KEYUP, WM_SYSKEYUP)

VK_F6, VK_F7, VK_F8, VK_F9, VK_F10 = 0x75, 0x76, 0x77, 0x78, 0x79


class KeyboardHook:
    """Hotkeys, swallowed so that the app in focus never sees them.

    `hotkeys` maps a virtual key to the action posted when it goes down. Windows
    repeats a held key at the keyboard's rate, and a toggle must fire once per
    press, so only the keys in `repeating` fire again while held.
    """

    def __init__(self, post: Callable[[str], None], hotkeys: dict[int, str],
                 repeating: Iterable[int] = ()):
        self._post = post
        self._hotkeys = dict(hotkeys)
        self._repeating = frozenset(repeating)
        self._held: set[int] = set()
        self._listener = None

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

    def _filter(self, msg, data) -> bool:
        listener = self._listener
        try:
            swallow = self.handle(msg, data.vkCode, data.dwExtraInfo or 0)
        except Exception:
            log.exception("keyboard hook")
            swallow = False
        if swallow and listener is not None:
            listener.suppress_event()  # raises; pynput answers the hook with 1
        return False

    def handle(self, msg: int, vk: int, extra: int) -> bool:
        """What one keyboard event means. True swallows it system-wide."""
        if extra == winput.INJECTED_TAG:
            return False  # a key I pressed myself is never a hotkey
        action = self._hotkeys.get(vk)
        if action is None:
            return False
        if msg in KEY_DOWN:
            if vk not in self._held or vk in self._repeating:
                self._held.add(vk)
                self._post(action)
        elif msg in KEY_UP:
            self._held.discard(vk)
        return True
