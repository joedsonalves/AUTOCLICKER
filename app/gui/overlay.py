"""A small badge at the top of the screen that says what the app is doing, over the game.

When I press F9 or F10 inside the game the window is behind it, and nothing
on screen said whether the key took. The badge does, and it must not cost
anything to do so:

- WS_EX_NOACTIVATE and showing with SWP_NOACTIVATE: it never takes the focus
  from the game when it appears;
- WS_EX_TRANSPARENT on a layered window: clicks fall through it to whatever is
  underneath;
- WS_EX_TOOLWINDOW: it is not in the taskbar nor in Alt+Tab.

It is shown and hidden with SetWindowPos/ShowWindow rather than Tk's
deiconify, which activates the window it shows.
"""
from __future__ import annotations

import ctypes
import tkinter as tk
from ctypes import wintypes

import customtkinter as ctk

from . import theme as t

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetWindowLongW.argtypes = (wintypes.HWND, ctypes.c_int)
user32.GetWindowLongW.restype = ctypes.c_long
user32.SetWindowLongW.argtypes = (wintypes.HWND, ctypes.c_int, ctypes.c_long)
user32.SetWindowLongW.restype = ctypes.c_long
user32.SetWindowPos.argtypes = (wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wintypes.UINT)
user32.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
user32.GetSystemMetrics.argtypes = (ctypes.c_int,)

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
HWND_TOPMOST = -1
SWP_NOSIZE, SWP_NOACTIVATE, SWP_SHOWWINDOW = 0x0001, 0x0010, 0x0040
SW_HIDE = 0
SM_CXSCREEN = 0
KEY = "#010203"  # the colour that turns see-through around the rounded badge
TOP_MARGIN = 14


class Overlay:
    def __init__(self, master):
        top = tk.Toplevel(master, bg=KEY)
        # A Toplevel takes the main window's title by default, and being topmost
        # it is the first match for that title: closing "the AutoClicker" by
        # title closed this badge and left the app running. It has its own
        # name, and nothing from outside can close it.
        top.title("AutoClicker — indicador")
        top.protocol("WM_DELETE_WINDOW", lambda: None)
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        top.attributes("-transparentcolor", KEY)
        top.geometry("+-4000+-4000")  # mapped once, far away, while the app itself is in front
        self.badge = ctk.CTkLabel(top, text="", height=34, corner_radius=17, bg_color=KEY,
                                  fg_color=t.GO, text_color=t.ON_COLOUR, font=t.font(14, "bold"))
        self.badge.pack()
        top.update_idletasks()
        top.update()
        self.top = top
        self.hwnd = int(top.wm_frame(), 16)
        style = user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT
                              | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
        user32.ShowWindow(self.hwnd, SW_HIDE)
        self.visible = False
        self._shown: tuple[str, str] | None = None

    def show(self, text: str, color: str) -> None:
        if (text, color) != self._shown:
            self._shown = (text, color)
            self.badge.configure(text=f"   {text}   ", fg_color=color)
            self.top.update_idletasks()
            self._place()
        elif not self.visible:
            self._place()

    def _place(self) -> None:
        width = self.top.winfo_reqwidth()
        x = (user32.GetSystemMetrics(SM_CXSCREEN) - width) // 2
        user32.SetWindowPos(self.hwnd, HWND_TOPMOST, x, TOP_MARGIN, 0, 0,
                            SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)
        self.visible = True

    def hide(self) -> None:
        if self.visible:
            user32.ShowWindow(self.hwnd, SW_HIDE)
            self.visible = False

    def destroy(self) -> None:
        self.hide()
        self.top.destroy()
