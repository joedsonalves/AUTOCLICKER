"""The look: one palette and one type scale, used by every part of the window.

Quiet surfaces so the few things that matter carry the colour: green to
start, red to stop or record, cyan to play, amber when something needs me.
Text is Segoe UI, the face Windows itself uses; numbers that change often
are tabular-width so the counters do not jitter.

The window has two faces, dark and light. Every colour that is not the same
in both is a (light, dark) pair, which customtkinter resolves for the face in
use and resolves again when the face changes — a widget given a pair once
follows every change by itself. The saturated fills under white text (start,
stop, record, play) read the same on both faces and stay single colours.
"""
from __future__ import annotations

import customtkinter as ctk

LIGHT, DARK = "light", "dark"
FACES = (LIGHT, DARK)

# --- colours: (light, dark) ----------------------------------------------------

BG = ("#EFF2F6", "#0D1117")          # the window
SURFACE = ("#FFFFFF", "#161B22")     # cards
SURFACE_2 = ("#F6F8FA", "#1C2330")   # inputs and quiet buttons inside cards
SURFACE_3 = ("#EAEEF2", "#263041")   # their hover
BORDER = ("#D0D7DE", "#2A3241")
TEXT = ("#1F2328", "#E6EDF3")
MUTED = ("#59636E", "#8B95A5")
FAINT = ("#8C959F", "#5C6675")

# The empty part of switches, sliders, the playback bar and the scrollbars: on
# a white card the hover grey of the inputs would hardly show.
TRACK = ("#B1BAC4", "#263041")
TRACK_HOVER = ("#959FAA", "#2A3241")
# The status pill when nothing runs. It carries white text, so the light face
# needs a grey dark enough for it.
IDLE = ("#6E7781", "#263041")
# A key slot waiting for its key.
WAITING = ("#FEF3C7", "#3A2A0A")

ACCENT = "#6366F1"                   # switches, sliders
ACCENT_HOVER = "#5458E0"
# The chosen part of a segmented choice. Its text is TEXT, dark on the light
# face, so the light face marks the choice with a pale indigo instead.
SELECTED = ("#C7D2FE", "#6366F1")
SELECTED_HOVER = ("#B4C0FD", "#5458E0")
# Handles stand out of their track, so on a white card a white one vanished: a
# switch that was on looked like half a pill. On the light face the switch's
# handle is dark grey, as in customtkinter's own light theme, and the slider's
# is indigo.
HANDLE = ("#4B5563", "#FFFFFF")
HANDLE_HOVER = ("#1F2937", "#E5E7EB")
SLIDER_HANDLE = ("#4F46E5", "#FFFFFF")
SLIDER_HANDLE_HOVER = ("#4338CA", "#E5E7EB")

ON_COLOUR = "#FFFFFF"                # text on a coloured button or badge
GO = "#16A34A"
GO_HOVER = "#15803D"
STOP = "#DC2626"
STOP_HOVER = "#B91C1C"
RECORD = "#E11D48"
RECORD_HOVER = "#BE123C"
PLAY = "#0891B2"
PLAY_HOVER = "#0E7490"
# Used as text too, so the light face takes the darker shade of each.
WARN = ("#B45309", "#F59E0B")
OK = ("#15803D", "#22C55E")
ERROR = ("#DC2626", "#F87171")

# --- type and spacing ----------------------------------------------------------

FAMILY = "Segoe UI"
NUMBERS = "Segoe UI Semibold"
RADIUS = 14
RADIUS_SMALL = 9
PAD = 16
GAP = 12


def font(size: int = 13, weight: str = "normal", family: str = FAMILY) -> ctk.CTkFont:
    """A font; only call it once the window exists (it is a Tk font underneath)."""
    return ctk.CTkFont(family=family, size=size, weight=weight)


def apply(face: str = DARK) -> None:
    ctk.set_appearance_mode(face if face in FACES else DARK)
    ctk.set_default_color_theme("blue")
