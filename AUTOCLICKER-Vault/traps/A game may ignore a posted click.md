---
tags: [trap, target-window, games]
date: 2026-11-03
---

# A game may ignore a posted click

My first test window for the background click was a Tk window. It reported
nothing at all — not for v1.5's click, and not for the corrected one either.
Tk does not take a button press from the message: it reads the real state of
the mouse button (`GetKeyState`), and a posted `WM_LBUTTONDOWN` does not change
that state. Only a plain Win32 window, whose window procedure reads the
message, showed where the clicks landed
([[A posted click is read in the window's own coordinates]]).

Games tend to work like Tk here, or read raw input, which posted messages never
reach. Roblox is one of them as far as I know; I have not measured it.

## Why it would cost

I would blame the coordinates, or the app, for a game that simply does not
listen to messages.

## What the app does

The window says it under the mode: "Alguns jogos (como o Roblox) ignoram
cliques em segundo plano." The normal mode (SendInput, the real cursor) is the
one that works in games. The background mode is for programs that read their
messages: most desktop apps, many launchers and browsers.
