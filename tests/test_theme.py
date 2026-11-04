"""The palette: what changes with the face is a (light, dark) pair, and stays legible on both."""
import re

import pytest

pytest.importorskip("customtkinter")

from app.gui import theme as t  # noqa: E402

HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
LIGHT, DARK = 0, 1

# What sits on a card or the window, or carries text: it has to change with the face.
CHANGES_WITH_THE_FACE = ("BG", "SURFACE", "SURFACE_2", "SURFACE_3", "BORDER", "TEXT", "MUTED",
                         "FAINT", "TRACK", "TRACK_HOVER", "IDLE", "WAITING", "SELECTED",
                         "SELECTED_HOVER", "HANDLE", "HANDLE_HOVER", "SLIDER_HANDLE",
                         "SLIDER_HANDLE_HOVER", "WARN", "OK", "ERROR")


def colours() -> dict:
    def is_colour(value) -> bool:
        return isinstance(value, str) and value.startswith("#")

    return {name: value for name, value in vars(t).items()
            if name.isupper() and (is_colour(value) or (isinstance(value, tuple)
                                                         and all(is_colour(v) for v in value)))}


def on(face: int, colour) -> str:
    return colour[face] if isinstance(colour, tuple) else colour


def contrast(a: str, b: str) -> float:
    """WCAG 2 contrast ratio between two #RRGGBB colours."""
    def luminance(colour: str) -> float:
        channels = (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
        r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_every_colour_is_one_colour_or_a_light_and_dark_pair():
    for name, value in colours().items():
        pair = value if isinstance(value, tuple) else (value,)
        assert len(pair) in (1, 2), name
        assert all(HEX.match(c) for c in pair), name


def test_what_sits_on_a_card_or_carries_text_changes_with_the_face():
    for name in CHANGES_WITH_THE_FACE:
        value = getattr(t, name)
        assert isinstance(value, tuple) and value[LIGHT] != value[DARK], name


@pytest.mark.parametrize("face", [LIGHT, DARK], ids=["light", "dark"])
def test_text_and_handles_stay_legible(face):
    c = lambda colour: on(face, colour)  # noqa: E731
    for text, ground in ((t.TEXT, t.SURFACE), (t.TEXT, t.BG), (t.TEXT, t.SURFACE_2),
                         (t.MUTED, t.SURFACE), (t.MUTED, t.BG), (t.WARN, t.SURFACE),
                         (t.WARN, t.WAITING), (t.OK, t.SURFACE), (t.ERROR, t.SURFACE),
                         (t.ON_COLOUR, t.IDLE)):
        assert contrast(c(text), c(ground)) >= 4.5, (text, ground)
    # The chosen segment was 3.8:1 on the dark face from the start; the light one is better.
    assert contrast(c(t.TEXT), c(t.SELECTED)) >= 3.5
    # Faint is meant to be faint: captions and empty slots.
    assert contrast(c(t.FAINT), c(t.SURFACE)) >= 2.9
    # A handle that vanishes on its card is a switch nobody can read.
    for handle in (t.HANDLE, t.SLIDER_HANDLE):
        assert contrast(c(handle), c(t.SURFACE)) >= 3


def test_an_unknown_face_falls_back_to_dark(monkeypatch):
    seen = []
    monkeypatch.setattr(t.ctk, "set_appearance_mode", seen.append)
    monkeypatch.setattr(t.ctk, "set_default_color_theme", lambda name: None)
    t.apply("sepia")
    t.apply(t.LIGHT)
    assert seen == [t.DARK, t.LIGHT]
