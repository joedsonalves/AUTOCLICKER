---
tags: [trap, hotkeys]
date: 2026-11-03
---

# Holding a key repeats it

Windows repeats a held key at the keyboard's rate — about 30 times a second
after a short delay — and the low-level hook sees every repeat as a new key
down. pynput calls `on_press` for each of them. v1.5 toggled on every call, so
holding F6 a little too long started and stopped the clicker over and over, and
it ended in whichever state the last repeat left it.

Found while writing the new hook, not in the list I made by reading v1.5.

## What the app does

The hook keeps the set of hotkeys that are down. A toggle (F6, and F9/F10 when
they arrive) fires when its key goes down and not again until it has come back
up; F7 and F8 are allowed to repeat, so holding F7 keeps speeding up, which is
what I want from them. Fixed in #4, with tests for both behaviours.
