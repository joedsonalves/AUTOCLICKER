---
tags: [decision, capture, player]
date: 2026-11-03
---

# ADR 007 — Playback keeps the recording's clock

**Status:** accepted · **Date:** 2026-11-03

## Context

F10 plays the capture back. A capture can be minutes long and dense — a move
every 5 ms — and a game reacts to timing: a jump pressed 40 ms late is a
different jump. Every wait overshoots by about half a millisecond on this
machine ([[2026-11-03 - Waits on this machine]]); waiting *between* events would
add that up, a few seconds late over a long capture.

## Decision

`app/player.py`:

- **An absolute schedule.** Event *n* of a pass goes out at
  `start_of_pass + t / speed`. A late event is sent as soon as possible and the
  next one is still due at its own time, so lateness never accumulates.
  Waiting is `timing.wait_until`, shared with the clicker: short sleeps
  towards a deadline, a stop noticed within 20 ms.
- **A pass lasts the whole capture**, including the pause I left before
  pressing F9 to stop, so a loop keeps my rhythm between passes. Never less
  than 50 ms, so a capture whose events all sit at t = 0 cannot flood the input
  queue in a loop.
- **Speed** 0.25× to 4×; **repetitions**, or a loop until F10 stops it.
- **Clicks and wheel turns move the cursor to where they happened first**, so a
  capture recorded without moves still clicks in the right places.
- **Nothing is left held.** Keys and buttons still down when a playback ends —
  stopped, replaced, or because the capture itself ends with something down —
  are released, keys in reverse order first.

## Consequences

- On the real desktop, a capture of four events due at 0, 50, 100 and 150 ms
  went out at 1, 51, 101 and 152 ms, every one tagged as mine
  ([[ADR 001 - Keys go out as scan codes, tagged as mine]]), at the exact
  pixels.
- Positions are absolute screen pixels: a capture replays where it was
  recorded. If the desktop changed size since, the window should say so; the
  player does not try to rescale.
