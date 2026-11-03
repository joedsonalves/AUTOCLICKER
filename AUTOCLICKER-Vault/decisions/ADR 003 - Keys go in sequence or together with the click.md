---
tags: [decision, clicker, keyboard]
date: 2026-11-03
---

# ADR 003 — Keys go in sequence or together with the click

**Status:** accepted · **Date:** 2026-11-03

## Context

[[Prompt v1 - as I wrote it]] asks for keys "em sequência ou em conjunto com o
click do mouse". Two readings were possible: *sequence vs. all at once* (how
the keys relate to each other) and *after the click vs. with the click* (how
they relate to the mouse). They are the same choice once the mouse has its own
switch, so one setting covers both.

## Decision

A cycle of `app/clicker.py` is one of two shapes:

| Mode | With the mouse on | With the mouse off |
|---|---|---|
| **Em sequência** | click(s), then each key: gap, down, hold, up | each key: down, hold, up, with a gap between keys |
| **Junto com o clique** | every key down, click(s) while held, hold, keys up in reverse | every key down, hold, up in reverse: a chord |

- **Hold** (default 50 ms): a game reads a held key once per frame, 33 ms
  apart at 30 fps, and misses a key that goes down and up between two frames.
  50 ms is down across at least one frame boundary even at 30 fps.
- **Gap** (default 50 ms): before every key of a sequence, so the click and
  each key arrive as separate inputs.
- The interval still separates cycles; the hold and the gaps happen inside a
  cycle, so a long sequence makes the cycle longer than the interval.
- In the background-window mode the keys are posted to the same window as the
  clicks, so neither ever reaches the window I am using.

## Consequences

- **No key is ever left down.** Every key a run presses is tracked until it
  comes back up; when the run ends — stopped by hand, by a restart, by its
  target closing — the ones still down are released in reverse order. A
  stopped run lets go within one 20 ms slice of its wait, and a restart waits
  for the old run to let go before the new one presses. Tested for both modes.
- A config with the mouse off and no keys does nothing, and says so
  (`has_work`), so the window can refuse to start it.
