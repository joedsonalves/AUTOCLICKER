---
tags: [trap, target-window, win32]
date: 2026-11-03
---

# A posted click is read in the window's own coordinates

v1.5's background mode took the cursor's **screen** position and posted it to
the window **in focus**. A `WM_LBUTTONDOWN` is read by the one window that gets
it, in that window's **client** coordinates — and the window in focus is the
top-level frame, while the thing under the cursor is usually a child control.

Measured with a plain Win32 window in another process (400×300, with a child
control at 20,20) that prints the clicks it receives. Aiming at the child's
point (100, 80), which is (428, 431) on the screen:

| how | who got it | at |
|---|---|---|
| v1.5: screen point → top-level window | the top-level | **428, 431** — outside its own 400×300 |
| fix: deepest window under the point → its client point | the child | **100, 80** |

And when I started the mode with the INICIAR button instead of F6, the window
in focus was the autoclicker itself, aimed at its own button (bug 2).

## Why it would cost

The mode that promises to click in the background clicked nowhere, or
somewhere else in the window, with ATIVO on the screen and the counter going up.

## What the app does

`target_at()` in `app/clicker.py` takes the deepest window under the cursor,
converts the point with `ScreenToClient`, and refuses any window of this
process — the window says to leave the mouse over the game and press F6.
Through the real engine the test child received every click at (100, 80).
pyautogui and pywin32 left with it: the app now needs only pynput. Fixed in #16.

See also [[A game may ignore a posted click]].
