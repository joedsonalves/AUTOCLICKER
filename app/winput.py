"""Windows input, straight from user32 through ctypes.

Everything the autoclicker sends to the mouse and the keyboard goes out from
here. I send keys as hardware scan codes, because a game reads the keyboard
below the virtual-key layer and ignores a key that arrives without one, and I
tag every event I inject so that my own hooks can tell my clicks and keys from
the ones I make with my hands.
"""
from __future__ import annotations

import ctypes
import os
from ctypes import wintypes
from dataclasses import dataclass

user32 = ctypes.WinDLL("user32", use_last_error=True)


@dataclass(frozen=True)
class KeySpec:
    """A key as the hook saw it, so it goes out exactly the same way."""
    vk: int
    scan: int = 0
    extended: bool = False
    name: str = ""

ULONG_PTR = ctypes.c_size_t

#: Every event I inject carries this in dwExtraInfo ("ACLK").
INJECTED_TAG = 0x41434C4B

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_XDOWN = 0x0080
MOUSEEVENTF_XUP = 0x0100
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000
MOUSEEVENTF_VIRTUALDESK = 0x4000
MOUSEEVENTF_ABSOLUTE = 0x8000

XBUTTON1 = 0x0001
XBUTTON2 = 0x0002
WHEEL_DELTA = 120

WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
WM_MBUTTONDOWN = 0x0207
WM_MBUTTONUP = 0x0208
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
MK_LBUTTON = 0x0001
MK_RBUTTON = 0x0002
MK_MBUTTON = 0x0010

MAPVK_VK_TO_VSC = 0
MAPVK_VK_TO_CHAR = 2

BUTTONS = ("left", "right", "middle", "x1", "x2")

# MapVirtualKey cannot be trusted with the extended bit: on this machine's
# ABNT2 layout it answers 0x4B for the left arrow, which is the scan code of
# Num 4, and the arrow only exists as "0x4B, extended". So the keys that live
# in the extended set are listed here, from the keyboard documentation.
EXTENDED_VKS = frozenset({
    0x03,                                # Break
    0x21, 0x22, 0x23, 0x24,              # Page Up, Page Down, End, Home
    0x25, 0x26, 0x27, 0x28,              # arrows
    0x2C, 0x2D, 0x2E,                    # Print Screen, Insert, Delete
    0x5B, 0x5C, 0x5D,                    # Windows keys, Menu
    0x6F,                                # Num /
    0x90,                                # Num Lock (0x45 without the bit is Pause)
    0xA3, 0xA5,                          # right Ctrl, right Alt
    *range(0xA6, 0xB8),                  # browser, volume, media and launch keys
})

# These have no scan code of their own that SendInput can carry (Pause is
# E1 1D 45, Print Screen comes back as Sys Req), or are media keys that are
# safer by virtual key; they go out by virtual key instead.
SEND_BY_VK = frozenset({0x03, 0x13, 0x2C, *range(0xA6, 0xB8)})


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


def _bind(name, argtypes, restype):
    fn = getattr(user32, name)
    fn.argtypes = argtypes
    fn.restype = restype
    return fn


_SendInput = _bind("SendInput", (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int), wintypes.UINT)
_MapVirtualKeyW = _bind("MapVirtualKeyW", (wintypes.UINT, wintypes.UINT), wintypes.UINT)
_GetKeyNameTextW = _bind("GetKeyNameTextW", (wintypes.LONG, wintypes.LPWSTR, ctypes.c_int), ctypes.c_int)
_GetSystemMetrics = _bind("GetSystemMetrics", (ctypes.c_int,), ctypes.c_int)
_GetCursorPos = _bind("GetCursorPos", (ctypes.POINTER(wintypes.POINT),), wintypes.BOOL)
_SetCursorPos = _bind("SetCursorPos", (ctypes.c_int, ctypes.c_int), wintypes.BOOL)
_WindowFromPoint = _bind("WindowFromPoint", (wintypes.POINT,), wintypes.HWND)
_GetAncestor = _bind("GetAncestor", (wintypes.HWND, wintypes.UINT), wintypes.HWND)
_GetWindowThreadProcessId = _bind(
    "GetWindowThreadProcessId", (wintypes.HWND, ctypes.POINTER(wintypes.DWORD)), wintypes.DWORD)
_GetWindowTextLengthW = _bind("GetWindowTextLengthW", (wintypes.HWND,), ctypes.c_int)
_GetWindowTextW = _bind("GetWindowTextW", (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int), ctypes.c_int)
_IsWindow = _bind("IsWindow", (wintypes.HWND,), wintypes.BOOL)
_GetForegroundWindow = _bind("GetForegroundWindow", (), wintypes.HWND)
_ScreenToClient = _bind("ScreenToClient", (wintypes.HWND, ctypes.POINTER(wintypes.POINT)), wintypes.BOOL)
_PostMessageW = _bind(
    "PostMessageW", (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM), wintypes.BOOL)

SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN = 76, 77
SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN = 78, 79
GA_ROOT = 2


def _send(*inputs: INPUT) -> int:
    """Hand the events to SendInput in one call, so nothing interleaves with them."""
    array = (INPUT * len(inputs))(*inputs)
    return _SendInput(len(inputs), array, ctypes.sizeof(INPUT))


# --- keyboard --------------------------------------------------------------

def scan_code_for(vk: int) -> tuple[int, bool]:
    """The scan code of a virtual key on the current layout, and whether it is extended."""
    return _MapVirtualKeyW(vk, MAPVK_VK_TO_VSC) & 0xFF, vk in EXTENDED_VKS


def key_input(vk: int, down: bool, scan: int | None = None, extended: bool | None = None) -> INPUT:
    """The INPUT that presses or releases a key.

    A key recorded or captured by my hook carries its own scan code and
    extended bit, and I send exactly those; otherwise I look them up.
    """
    if scan is None:
        scan = scan_code_for(vk)[0]
    if extended is None:
        extended = vk in EXTENDED_VKS
    scan &= 0xFF  # AltGr's fake Ctrl arrives as 0x21D
    flags = 0 if down else KEYEVENTF_KEYUP
    if extended:
        flags |= KEYEVENTF_EXTENDEDKEY
    if scan and vk not in SEND_BY_VK:
        ki = KEYBDINPUT(wVk=0, wScan=scan, dwFlags=flags | KEYEVENTF_SCANCODE,
                        time=0, dwExtraInfo=INJECTED_TAG)
    else:
        ki = KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=INJECTED_TAG)
    return INPUT(type=INPUT_KEYBOARD, u=_INPUTUNION(ki=ki))


def send_key(vk: int, down: bool, scan: int | None = None, extended: bool | None = None) -> bool:
    return _send(key_input(vk, down, scan, extended)) == 1


# --- mouse -----------------------------------------------------------------

_BUTTON_FLAGS = {
    "left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP, 0),
    "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP, 0),
    "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP, 0),
    "x1": (MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP, XBUTTON1),
    "x2": (MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP, XBUTTON2),
}


def _mouse(flags: int, dx: int = 0, dy: int = 0, data: int = 0) -> INPUT:
    mi = MOUSEINPUT(dx=dx, dy=dy, mouseData=data & 0xFFFFFFFF, dwFlags=flags,
                    time=0, dwExtraInfo=INJECTED_TAG)
    return INPUT(type=INPUT_MOUSE, u=_INPUTUNION(mi=mi))


def button_input(button: str, down: bool) -> INPUT:
    press, release, data = _BUTTON_FLAGS[button]
    return _mouse(press if down else release, data=data)


def mouse_button(button: str, down: bool) -> bool:
    return _send(button_input(button, down)) == 1


def click(button: str = "left", count: int = 1) -> int:
    """Press and release a button `count` times in one SendInput call; returns the clicks sent."""
    pairs = []
    for _ in range(count):
        pairs += [button_input(button, True), button_input(button, False)]
    return _send(*pairs) // 2


def wheel(delta: int, horizontal: bool = False) -> bool:
    """Turn the wheel by `delta` (120 is one notch; positive is away from me, or right)."""
    return _send(_mouse(MOUSEEVENTF_HWHEEL if horizontal else MOUSEEVENTF_WHEEL, data=delta)) == 1


def virtual_screen() -> tuple[int, int, int, int]:
    """Left, top, width and height of the whole desktop, every monitor included."""
    return (_GetSystemMetrics(SM_XVIRTUALSCREEN), _GetSystemMetrics(SM_YVIRTUALSCREEN),
            _GetSystemMetrics(SM_CXVIRTUALSCREEN), _GetSystemMetrics(SM_CYVIRTUALSCREEN))


def normalize(x: int, y: int, screen: tuple[int, int, int, int]) -> tuple[int, int]:
    """Screen pixels to the 0..65535 coordinates of an absolute move.

    Windows takes pixel = floor(n × width / 65536). floor(x × 65536 / width) + 1
    is the smallest n that lands exactly on x, for any width up to 65536.
    """
    left, top, width, height = screen
    nx = ((x - left) * 65536) // max(width, 1) + 1
    ny = ((y - top) * 65536) // max(height, 1) + 1
    return min(max(nx, 0), 65535), min(max(ny, 0), 65535)


def move_to(x: int, y: int, screen: tuple[int, int, int, int] | None = None) -> None:
    """Move the cursor to a screen pixel as a real mouse move.

    An absolute SendInput reaches the window as a mouse move and reaches the
    raw-input stream that games read; SetCursorPos only does the first. If
    the rounding still missed the pixel, SetCursorPos puts it right.
    """
    screen = screen or virtual_screen()
    nx, ny = normalize(x, y, screen)
    _send(_mouse(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK, nx, ny))
    if cursor_pos() != (x, y):
        _SetCursorPos(x, y)


def cursor_pos() -> tuple[int, int]:
    pt = wintypes.POINT()
    _GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


# --- windows ---------------------------------------------------------------

def window_at(x: int, y: int) -> int:
    """The deepest visible, enabled window under a screen point."""
    return _WindowFromPoint(wintypes.POINT(x, y)) or 0


def root_of(hwnd: int) -> int:
    return _GetAncestor(hwnd, GA_ROOT) or 0


def window_pid(hwnd: int) -> int:
    pid = wintypes.DWORD()
    _GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def is_mine(hwnd: int) -> bool:
    """Whether a window belongs to this process: the main window, a dialog, a dropdown."""
    return bool(hwnd) and window_pid(hwnd) == os.getpid()


def window_title(hwnd: int) -> str:
    length = _GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    _GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def is_window(hwnd: int) -> bool:
    return bool(hwnd) and bool(_IsWindow(hwnd))


def foreground_window() -> int:
    return _GetForegroundWindow() or 0


def screen_to_client(hwnd: int, x: int, y: int) -> tuple[int, int]:
    pt = wintypes.POINT(x, y)
    _ScreenToClient(hwnd, ctypes.byref(pt))
    return pt.x, pt.y


def make_lparam(low: int, high: int) -> int:
    """Two signed 16-bit coordinates packed the way mouse messages carry them."""
    return ((high & 0xFFFF) << 16) | (low & 0xFFFF)


def key_lparam(scan: int, extended: bool, down: bool) -> int:
    """The lParam of WM_KEYDOWN / WM_KEYUP: repeat 1, scan code, extended bit, transition bits."""
    lp = 1 | ((scan & 0xFF) << 16) | ((1 if extended else 0) << 24)
    if not down:
        lp |= (1 << 30) | (1 << 31)
    return lp


_POSTED_BUTTONS = {
    "left": (WM_LBUTTONDOWN, WM_LBUTTONUP, MK_LBUTTON),
    "right": (WM_RBUTTONDOWN, WM_RBUTTONUP, MK_RBUTTON),
    "middle": (WM_MBUTTONDOWN, WM_MBUTTONUP, MK_MBUTTON),
}


def post_click(hwnd: int, cx: int, cy: int, button: str = "left") -> bool:
    """Post a click to a window at client coordinates, without touching the real cursor."""
    down, up, mk = _POSTED_BUTTONS.get(button, _POSTED_BUTTONS["left"])
    lp = make_lparam(cx, cy)
    ok = _PostMessageW(hwnd, WM_MOUSEMOVE, 0, lp)
    ok = _PostMessageW(hwnd, down, mk, lp) and ok
    return bool(_PostMessageW(hwnd, up, 0, lp) and ok)


def post_key(hwnd: int, vk: int, down: bool, scan: int | None = None,
             extended: bool | None = None) -> bool:
    """Post a key to a window, the way a keyboard message would arrive."""
    if scan is None:
        scan = scan_code_for(vk)[0]
    if extended is None:
        extended = vk in EXTENDED_VKS
    lp = key_lparam(scan, bool(extended), down)
    return bool(_PostMessageW(hwnd, WM_KEYDOWN if down else WM_KEYUP, vk, lp))


# --- names -----------------------------------------------------------------

_KEY_NAMES = {
    0x03: "Break", 0x08: "Backspace", 0x09: "Tab", 0x0C: "Clear", 0x0D: "Enter",
    0x10: "Shift", 0x11: "Ctrl", 0x12: "Alt", 0x13: "Pause", 0x14: "Caps Lock",
    0x1B: "Esc", 0x20: "Espaço", 0x21: "Page Up", 0x22: "Page Down", 0x23: "End",
    0x24: "Home", 0x25: "←", 0x26: "↑", 0x27: "→", 0x28: "↓", 0x2C: "Print Screen",
    0x2D: "Insert", 0x2E: "Delete", 0x5B: "Win", 0x5C: "Win dir.", 0x5D: "Menu",
    0x6A: "Num *", 0x6B: "Num +", 0x6D: "Num -", 0x6F: "Num /", 0x90: "Num Lock",
    0x91: "Scroll Lock", 0xA0: "Shift esq.", 0xA1: "Shift dir.", 0xA2: "Ctrl esq.",
    0xA3: "Ctrl dir.", 0xA4: "Alt", 0xA5: "Alt Gr", 0xAD: "Mudo", 0xAE: "Volume -",
    0xAF: "Volume +", 0xB0: "Próxima faixa", 0xB1: "Faixa anterior", 0xB2: "Parar mídia",
    0xB3: "Play/Pause",
}


def key_name(vk: int, scan: int = 0, extended: bool = False) -> str:
    """A short pt-BR label for a key, the way it is printed on my keyboard."""
    if vk == 0x0D and extended:
        return "Num Enter"
    if vk in _KEY_NAMES:
        return _KEY_NAMES[vk]
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        return chr(vk)
    if 0x60 <= vk <= 0x69:
        return f"Num {vk - 0x60}"
    if 0x70 <= vk <= 0x87:
        return f"F{vk - 0x6F}"
    char = _MapVirtualKeyW(vk, MAPVK_VK_TO_CHAR) & 0xFFFF  # the top bit marks a dead key
    if char >= 0x20:
        label = chr(char).upper()
        return f"Num {label}" if vk in (0x6C, 0x6E, 0xC2) else label
    scan = scan or scan_code_for(vk)[0]
    buf = ctypes.create_unicode_buffer(64)
    if scan and _GetKeyNameTextW((scan << 16) | ((1 if extended else 0) << 24), buf, 64):
        return buf.value
    return f"Tecla {vk:#04x}"


# --- DPI -------------------------------------------------------------------

def make_dpi_aware() -> None:
    """Make this process read and write physical pixels.

    The hooks report physical coordinates; a process that is not DPI aware
    sees scaled ones from GetCursorPos and SetCursorPos, and a recording would
    replay off by the scaling factor. I use the same awareness customtkinter
    asks for, so whichever call comes first, both agree.
    """
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        try:
            user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass
