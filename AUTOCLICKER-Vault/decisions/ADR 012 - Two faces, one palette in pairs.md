---
tags: [decision, ui]
date: 2026-11-04
---

# ADR 012 — Two faces, one palette in pairs

**Status:** accepted · **Date:** 2026-11-04

## Context

"adicione também light mode (sol e lua)." The window was dark only: every
colour in `app/gui/theme.py` was a single hex string, and a few more were
written straight into the widgets — white text on coloured buttons, the brown
of a slot waiting for its key, the white handles of switches and the slider.

## Decision

- **Pairs.** Every colour that is not the same on both faces is a
  `(light, dark)` pair in `theme.py`. customtkinter resolves a pair for the face
  in use, and again on every change of face, so each widget follows by itself:
  nothing in the window repaints by hand. The colours that were written into
  the widgets moved into the palette (`ON_COLOUR`, `WAITING`, `HANDLE`,
  `SLIDER_HANDLE`, `IDLE`, `TRACK`, `SELECTED`).
- **The dark half is what the window had.** Checked by photographing both tabs
  in the state of the README's pictures and comparing: identical, pixel for
  pixel, inside the window's rounded corners.
- **The light face**: white cards on a light grey window (`#EFF2F6`), dark text
  (`#1F2328`), the same indigo, and the same saturated fills to start, stop,
  record and play — they read the same under white text on both faces.
- **Colours that carry text** take the darker shade on the light face: amber
  `#B45309`, green `#15803D`, red `#DC2626`, all 4.5:1 or better on a white card.
  The pill at rest is a grey dark enough for white text (`#6E7781`); the chosen
  part of a segmented choice is a pale indigo, because its text is dark there.
- **Handles stand out of their track**, so on a white card a white handle
  vanished: a switch that was on looked like half a pill. On the light face the
  switch's handle is dark grey, as in customtkinter's own light theme, and the
  slider's is indigo.
- `tests/test_theme.py` holds the rules: what sits on a card or carries text is
  a pair, and every contrast stays above its floor on both faces.

### The sun and the moon (#29)

- **Both symbols, always**, at the top right of the header, the face in use lit
  — a segmented ☀ | ☾. A lone sun would leave me guessing whether it means "it
  is light" or "make it light". The symbols are text from Segoe UI Symbol, like
  ▶ ■ ●.
- **Remembered** in `config.json` (`window.face`) and **set before the window
  exists**: switching a face withdraws the window and shows it again, because
  that is how customtkinter repaints the title bar on Windows (5.2.2 and 6.0.0
  alike). Doing it at launch would flash the window once in the wrong face.
- A click switches the whole window at once. Checked by photograph: a window
  born dark and switched to light is identical, pixel for pixel, to one born
  light. Dark stays the default; anything but `"light"` or `"dark"` in the file
  opens dark.

## Consequences

- A new colour is given as a pair, or it is the same on both faces.
- The badge over the game looks the same on both faces: its colours are the
  saturated fills.
- Photographing the window without covering the game needed a new way —
  [[A window off the screen is never painted]].
