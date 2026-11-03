---
tags: [decision, window, hotkeys]
date: 2026-11-03
---

# ADR 008 — One thing drives the input at a time

**Status:** accepted · **Date:** 2026-11-03

## Context

With the Captura tab there are three things that can drive or watch my mouse
and keyboard: the clicker (F6), the recorder (F9) and the player (F10). Two at
once make no sense and some combinations are harmful: a playback while the
clicker clicks fights over the cursor; recording while playing would record
nothing (playback input is tagged as mine) but look as if it worked.

## Decision

Starting any of the three stops the other two first:

| I press | while | it does |
|---|---|---|
| F6 | recording or playing | stops that, then starts clicking |
| F9 | clicking or playing | stops that, then starts recording |
| F10 | clicking | stops the clicker, then plays |
| F10 | **recording** | stops the recording and plays it right away |

The last row is a shortcut on purpose: record, F10, watch it. An F9 pressed
twice by accident records nothing, and an empty recording never replaces the
capture I already had.

Starting to record also leaves any key-slot capture, and switches the window
to the Captura tab (without raising the window, so the game keeps focus).

## Consequences

- No combination of hotkeys leaves two engines running.
- The hotkeys keep working from inside the game: the window never has to be in
  front for any of this.
