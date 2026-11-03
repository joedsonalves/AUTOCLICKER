---
tags: [trap, keyboard, abnt2]
date: 2026-11-03
---

# AltGr is two keys

On an ABNT2 keyboard — mine — AltGr does not arrive as one key. Windows sends
a **left Ctrl** first, with scan code `0x21D` (the real left Ctrl is `0x1D`),
and then the **right Alt** (`0x38`, extended). That is how AltGr behaves as
Ctrl+Alt to the programs that expect it.

## Why it would cost

A key slot that takes "the next key pressed" would bind Ctrl esq. when I pressed
AltGr, and the automation would press Ctrl in a loop — Ctrl+whatever in the game
— while the slot said one thing and I had meant another. In a recording, the
fake Ctrl is part of what really happened, so there it must stay.

## What the app does

When capturing a key for a slot, `app/hooks.py` swallows a left Ctrl whose scan
code is `0x21D` and waits for the right Alt that follows, which is captured as
**Alt Gr**; both releases are swallowed too. `winput.key_input` masks recorded
scan codes to their low byte, so a replayed fake Ctrl goes out as a plain left
Ctrl, which is what AltGr needs on the way out. Tested in #7.
