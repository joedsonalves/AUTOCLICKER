---
tags: [decision, ui]
date: 2026-11-03
---

# ADR 009 — The new face is customtkinter, one palette

**Status:** accepted · **Date:** 2026-11-03

## Context

"O UI/UX tá horrível." v1.5's window is plain tkinter in the `clam` theme:
grooved LabelFrames, labels whose background does not match the frame they sit
in (a dark box behind every caption), emoji drawn as monochrome boxes, a fixed
380 px slider in a column that does not follow the window's width, and
everything in one long scroll. The features I added since were built in the
same style on purpose — the new face comes at the end, as I asked.

## Decision

- **customtkinter.** It draws rounded, anti-aliased widgets on top of Tk, gives
  the window a dark title bar on Windows, scales with the monitor's DPI, and is
  already installed in both interpreters on this machine (5.2.2 under `py`,
  6.0.0 under `python`). Only options that 5.2.2 has are used; 6.0.0 only adds
  options (`border_width` on labels, `orientation`, `scroll_step`,
  `segmented_button_font`), compared parameter by parameter.
- **One palette and type scale** in `app/gui/theme.py`: near-black surfaces,
  one accent (indigo) for controls, and colour reserved for meaning — green
  starts, red stops and records, cyan plays, amber warns. Segoe UI throughout.
- **Shared pieces** in `app/gui/widgets.py`: a card with a coloured mark and a
  title, a −/+ stepper that can also be typed in, a stat tile, a status pill,
  big action buttons, quiet secondary buttons, switches and segmented
  choices. Every card looks like every other card because it is the same card.
- **My own tab switcher** (a segmented button over plain frames) instead of
  `CTkTabview`, whose tab font cannot be set in 5.2.2.
- No emoji in the interface; ▶ ■ ● are in Segoe UI and render as text.
- Since 2026-11-04 the palette has a light face too, every colour that changes
  a (light, dark) pair — [[ADR 012 - Two faces, one palette in pairs]].

## Consequences

- The pieces render identically under 5.2.2 and 6.0.0 (photographed both).
- One more library to install; the missing-library dialog
  ([[A message about a failed import must come before the import]]) already
  knows its name.
