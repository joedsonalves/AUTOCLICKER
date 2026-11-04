"""The pieces the window is built from, so every card looks like every other card.

Only constructor options that customtkinter 5.2.2 has are used: the machine
runs 5.2.2 under `py` and 6.0.0 under `python`, and 6.0.0 only adds options.
"""
from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from . import theme as t


class Card(ctk.CTkFrame):
    """A rounded panel with a coloured mark, a title, an optional line under it, and a body."""

    def __init__(self, master, title: str, subtitle: str = "", accent: str = t.ACCENT):
        super().__init__(master, fg_color=t.SURFACE, corner_radius=t.RADIUS,
                         border_width=1, border_color=t.BORDER)
        self.columnconfigure(0, weight=1)
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=t.PAD, pady=(14, 0))
        ctk.CTkFrame(head, width=4, height=18, corner_radius=2, fg_color=accent).pack(side="left")
        ctk.CTkLabel(head, text=title, font=t.font(15, "bold"), text_color=t.TEXT).pack(
            side="left", padx=(10, 0))
        self.head = head
        row = 1
        if subtitle:
            hint(self, subtitle).grid(row=1, column=0, sticky="ew", padx=t.PAD, pady=(4, 0))
            row = 2
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=row, column=0, sticky="ew", padx=t.PAD, pady=(10, 16))
        self.body.columnconfigure(1, weight=1)


def hint(master, text: str, color: str = t.MUTED, size: int = 12) -> ctk.CTkLabel:
    """A quiet line of explanation that wraps inside its card."""
    return ctk.CTkLabel(master, text=text, font=t.font(size), text_color=color, justify="left",
                        anchor="w", wraplength=440)


def label(master, text: str, color: str = t.TEXT, size: int = 13, weight: str = "normal") -> ctk.CTkLabel:
    return ctk.CTkLabel(master, text=text, font=t.font(size, weight), text_color=color, anchor="w")


def big_button(master, text: str, command: Callable, color: str, hover: str,
               height: int = 52) -> ctk.CTkButton:
    return ctk.CTkButton(master, text=text, command=command, height=height, corner_radius=12,
                         fg_color=color, hover_color=hover, text_color=t.ON_COLOUR,
                         font=t.font(16, "bold"))


def quiet_button(master, text: str, command: Callable, width: int = 0) -> ctk.CTkButton:
    """A secondary action: same height as an input, no colour until hovered."""
    options = dict(text=text, command=command, height=34, corner_radius=t.RADIUS_SMALL,
                   fg_color=t.SURFACE_2, hover_color=t.SURFACE_3, text_color=t.TEXT,
                   border_width=1, border_color=t.BORDER, font=t.font(13))
    if width:
        options["width"] = width
    return ctk.CTkButton(master, **options)


def switch(master, text: str, command: Callable | None = None, on: bool = False) -> ctk.CTkSwitch:
    widget = ctk.CTkSwitch(master, text=text, command=command, font=t.font(13),
                           text_color=t.TEXT, progress_color=t.ACCENT, button_color=t.HANDLE,
                           button_hover_color=t.HANDLE_HOVER, fg_color=t.TRACK)
    if on:
        widget.select()
    return widget


def segmented(master, values: list[str], command: Callable | None = None,
              value: str | None = None) -> ctk.CTkSegmentedButton:
    widget = ctk.CTkSegmentedButton(master, values=values, command=command, height=34,
                                    font=t.font(13), fg_color=t.SURFACE_2,
                                    selected_color=t.SELECTED, selected_hover_color=t.SELECTED_HOVER,
                                    unselected_color=t.SURFACE_2,
                                    unselected_hover_color=t.SURFACE_3, text_color=t.TEXT,
                                    corner_radius=t.RADIUS_SMALL)
    widget.set(value if value is not None else values[0])
    return widget


class FaceToggle(ctk.CTkSegmentedButton):
    """The sun and the moon: the window's light and dark faces, the one in use lit.

    Both are always there, so the toggle says which face is on rather than
    leaving me to guess whether a lone sun means "it is light" or "make it
    light". The symbols are text (Segoe UI Symbol), like ▶ ■ ●.
    """

    SYMBOLS = {t.LIGHT: "☀", t.DARK: "☾"}

    def __init__(self, master, command: Callable[[str], None], face: str = t.DARK):
        self._face_of = {symbol: name for name, symbol in self.SYMBOLS.items()}
        super().__init__(master, values=list(self.SYMBOLS.values()), height=28, width=76,
                         corner_radius=14, font=t.font(15), fg_color=t.SURFACE_2,
                         selected_color=t.SELECTED, selected_hover_color=t.SELECTED_HOVER,
                         unselected_color=t.SURFACE_2, unselected_hover_color=t.SURFACE_3,
                         text_color=t.TEXT, command=lambda symbol: command(self._face_of[symbol]))
        self.show(face)

    @property
    def face(self) -> str:
        return self._face_of[self.get()]

    def show(self, face: str) -> None:
        self.set(self.SYMBOLS[face])


def entry(master, width: int = 70, justify: str = "center", **options) -> ctk.CTkEntry:
    return ctk.CTkEntry(master, width=width, height=34, corner_radius=t.RADIUS_SMALL,
                        fg_color=t.SURFACE_2, border_color=t.BORDER, text_color=t.TEXT,
                        font=t.font(13), justify=justify, **options)


class Stepper(ctk.CTkFrame):
    """A small whole number: − and + around a box that can also be typed in."""

    def __init__(self, master, value: int, low: int, high: int,
                 command: Callable[[int], None] | None = None, width: int = 56):
        super().__init__(master, fg_color="transparent")
        self.low, self.high, self._command = low, high, command
        self._value = value
        button = dict(width=34, height=34, corner_radius=t.RADIUS_SMALL, fg_color=t.SURFACE_2,
                      hover_color=t.SURFACE_3, text_color=t.TEXT, border_width=1,
                      border_color=t.BORDER, font=t.font(16, "bold"))
        self.minus = ctk.CTkButton(self, text="−", command=lambda: self.set(self._value - 1, True), **button)
        self.box = entry(self, width=width)
        self.plus = ctk.CTkButton(self, text="+", command=lambda: self.set(self._value + 1, True), **button)
        self.minus.pack(side="left")
        self.box.pack(side="left", padx=6)
        self.plus.pack(side="left")
        self.box.bind("<Return>", lambda e: self._typed())
        self.box.bind("<FocusOut>", lambda e: self._typed())
        self.set(value)

    def get(self) -> int:
        return self._value

    def set(self, value: int, notify: bool = False) -> None:
        value = min(max(int(value), self.low), self.high)
        changed = value != self._value
        self._value = value
        self.box.delete(0, "end")
        self.box.insert(0, str(value))
        if notify and changed and self._command:
            self._command(value)

    def _typed(self) -> None:
        try:
            self.set(int(self.box.get().strip()), True)
        except ValueError:
            self.set(self._value)

    def enable(self, on: bool) -> None:
        state = "normal" if on else "disabled"
        for widget in (self.minus, self.box, self.plus):
            widget.configure(state=state)


class StatTile(ctk.CTkFrame):
    """A number that changes while something runs, under a small caption."""

    def __init__(self, master, caption: str, value: str = "0"):
        super().__init__(master, fg_color=t.SURFACE, corner_radius=12, border_width=1,
                         border_color=t.BORDER)
        ctk.CTkLabel(self, text=caption.upper(), font=t.font(11, "bold"),
                     text_color=t.FAINT).pack(padx=12, pady=(10, 0))
        self.value = ctk.CTkLabel(self, text=value, font=t.font(20, "bold", t.NUMBERS),
                                  text_color=t.TEXT)
        self.value.pack(padx=12, pady=(0, 10))
        self._shown = value

    def set(self, text: str) -> None:
        if text != self._shown:  # Tk redraws on every configure; skip the ones that change nothing
            self._shown = text
            self.value.configure(text=text)


class Pill(ctk.CTkLabel):
    """What the app is doing right now, as a coloured badge."""

    def __init__(self, master):
        super().__init__(master, text="", corner_radius=999, height=28, font=t.font(12, "bold"),
                         text_color=t.ON_COLOUR, fg_color=t.IDLE)
        self._shown = None

    def set(self, text: str, color: str) -> None:
        if (text, color) != self._shown:
            self._shown = (text, color)
            self.configure(text=f"  {text}  ", fg_color=color)
