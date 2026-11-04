---
tags: [decision, ui, overlay]
date: 2026-11-03
---

# ADR 010 — The badge never takes the focus nor a click

**Status:** accepted · **Date:** 2026-11-03

## Context

F6, F9 and F10 are pressed from inside the game, with the AutoClicker's window
behind it. Nothing on screen said whether the key took: I would find out that a
recording never started when F10 had nothing to play. But anything drawn over
the game is dangerous: a window that takes the focus when it appears steals
keys from the game, and one that takes clicks blocks the clicks it should be
reporting.

## Decision

`app/gui/overlay.py`: a small rounded badge at the top centre of the screen —
"● GRAVANDO · 0:12", "▶ REPRODUZINDO · 2 de 5", "● CLICANDO · 10,0 cliques/s" —
hidden whenever nothing runs.

- A borderless, topmost Tk Toplevel whose corners are a transparent colour key.
- Extended styles set once: `WS_EX_NOACTIVATE` (never the foreground window),
  `WS_EX_TRANSPARENT` on a layered window (clicks fall through it),
  `WS_EX_TOOLWINDOW` (not in the taskbar nor in Alt+Tab).
- Shown with `SetWindowPos(HWND_TOPMOST, …, SWP_NOACTIVATE | SWP_SHOWWINDOW)` and
  hidden with `ShowWindow(SW_HIDE)`, never with Tk's `deiconify`, which activates.
- Created once, while the app itself is in front; mapped far off screen first.
- Its own title, and nothing from outside can close it
  ([[A Toplevel inherits the main window's title]]).
- **On by default, with a switch** in the header (*Indicador na tela*): I record
  videos, and the badge would be in them.

## Consequences

Measured with Roblox in front: creating and showing the badge left Roblox the
foreground window; `WindowFromPoint` at the badge's centre returned the window
underneath, not the badge; the four styles were set; hiding it hid it. In the
real app, F9 by hand put "● GRAVANDO · 0:01" over the game and the focus stayed
where it was. Games in exclusive full screen draw over everything and will hide
it; Roblox runs borderless, where it shows.
