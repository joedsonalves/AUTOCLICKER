---
tags: [session]
date: 2026-11-04
---

# 2026-11-04 — A light face, Limpar, and a night left open

[[Prompt v3 - as I wrote it]] asked for four things: carry on; a light mode with
a sun and a moon; the autoclicker's configuration kept between sessions, with
a button to clear it; and why the window was found closed in the morning after
a night running. Halfway through the last one I asked to leave it and move on.
One pull request per change, #28 to #32.

## The order it was built in

1. **The palette in pairs** (#28): every colour that changes with the face is a
   (light, dark) pair, and the dark face stayed pixel-identical —
   [[ADR 012 - Two faces, one palette in pairs]].
2. **The sun and the moon** (#29), in the header, remembered, and set before the
   window exists.
3. **Kept, and said so** (#30): a line under the cards; `config.json` within half
   a second of a change; a failure to write it said in red instead of swallowed
   — [[ADR 011 - The window remembers, in config.json]].
4. **Limpar** (#31): the Autoclicker tab back to its defaults, after a yes.
5. **The README in both faces, and this note** (#32).

## The night of 2026-11-03

What I had found when I asked to stop, kept as the starting point if the window
ever closes on its own again:

- Windows recorded no crash of `python.exe` that night, nor in the 90 days
  before — and it does record other programs' crashes on this machine. No
  restart, sleep, log-off or update restart that night either.
- Roblox ran from 20:49 to 06:03. From 23:53 on it was teleported back into the
  same server every 17 min 04 s, which is what the game does to a player who
  sends nothing: from about 23:36 nothing seems to have reached Roblox — not
  from the AutoClicker, not from me.
- No `config.json` had ever been written: no setting was changed in a session
  long enough to save it.
- The session before did not touch it: the command that killed AutoClicker
  processes at 23:23 killed only the instance it had opened (none other was
  running), and the settings check at 23:29 found no `config.json` and would
  have refused to touch one.
- The app keeps no log of its own, so whatever ended it — an exception escaping
  the main loop, the console closed, the process killed — left nothing behind.
  A log file next to the program is in the ideas of the [[State of play]].

## What went wrong

- **GitHub's GraphQL API** refused to open #28, twice ("Something went wrong
  while executing your query"). The REST API opened it, and `ship.sh` now falls
  back to it on its own.
- **The photographs.** A window born off the screen came back blank —
  [[A window off the screen is never painted]]. Born see-through on the screen
  and sent behind every other window, it photographed right and never covered
  the game.
- **A white handle on a white card** vanished: on the light face a switch that
  was on looked like half a pill. Caught by a photograph, not by a test; the
  handle is dark grey on the light face now, and `tests/test_theme.py` checks
  that a handle stands out of its card.

## Numbers

- Tests: 254 → 269, under both interpreters.
- The dark face before and after #28: identical, pixel for pixel, inside the
  window's rounded corners. A window switched to light by the sun: identical to
  one born light.
