---
tags: [trap, tkinter, overlay]
date: 2026-11-03
---

# A Toplevel inherits the main window's title

The first check of the badge in the real app ended with the app still running
ten seconds after I closed it — with its keyboard hook swallowing F6–F10 on my
machine until I killed the process.

My script found "the AutoClicker" with `FindWindow(None, "AutoClicker TURBO
3.0")` and posted `WM_CLOSE` to it. Listing the process's windows showed two
`TkTopLevel` windows with that title: the main window, and the badge — a Tk
Toplevel takes its application's title unless it is given one. Being topmost,
the badge came first in Z order, so `FindWindow` returned it, and Tk answered
`WM_CLOSE` by destroying the badge alone.

## Why it would cost

Anything that finds the app by its title — a script, a launcher, a tool that
closes windows — would find a hidden badge. And with the badge destroyed, the
next 30 ms turn of the window raised on it and booked no turn after that: the
hotkeys and counters would have died for the rest of the session.

## What the app does

- The badge is titled "AutoClicker — indicador" and ignores `WM_DELETE_WINDOW`.
- The window's 30 ms turn books the next one in a `finally`: an exception in one
  turn is printed and the next turn happens anyway; a test makes a turn raise
  and checks the next is booked.

Posting `WM_CLOSE` to the visible main window closed the app with exit code 0
and an empty stderr, the badge gone with it. Found and fixed in #24.
