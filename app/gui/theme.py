"""The look: one palette and one type scale, used by every part of the window.

Dark, quiet surfaces so the few things that matter carry the colour: green
to start, red to stop or record, cyan to play, amber when something needs
me. Text is Segoe UI, the face Windows itself uses; numbers that change
often are tabular-width so the counters do not jitter.
"""
from __future__ import annotations

import customtkinter as ctk

# --- colours -------------------------------------------------------------

BG = "#0D1117"          # the window
SURFACE = "#161B22"     # cards
SURFACE_2 = "#1C2330"   # inputs and quiet buttons inside cards
SURFACE_3 = "#263041"   # their hover
BORDER = "#2A3241"
TEXT = "#E6EDF3"
MUTED = "#8B95A5"
FAINT = "#5C6675"

ACCENT = "#6366F1"      # switches, sliders, the selected tab
ACCENT_HOVER = "#5458E0"
GO = "#16A34A"
GO_HOVER = "#15803D"
STOP = "#DC2626"
STOP_HOVER = "#B91C1C"
RECORD = "#E11D48"
RECORD_HOVER = "#BE123C"
PLAY = "#0891B2"
PLAY_HOVER = "#0E7490"
WARN = "#F59E0B"
OK = "#22C55E"
ERROR = "#F87171"

# --- type and spacing ----------------------------------------------------

FAMILY = "Segoe UI"
NUMBERS = "Segoe UI Semibold"
RADIUS = 14
RADIUS_SMALL = 9
PAD = 16
GAP = 12


def font(size: int = 13, weight: str = "normal", family: str = FAMILY) -> ctk.CTkFont:
    """A font; only call it once the window exists (it is a Tk font underneath)."""
    return ctk.CTkFont(family=family, size=size, weight=weight)


def apply() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
